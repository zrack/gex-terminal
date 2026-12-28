"""12F.6 workload assumptions and terminal accounting for interrupted studies."""

from collections import Counter
import math

from . import incremental, paired_review, study_allocation, study_series
from .offline_receipts import check, number, reproduce, require, seal, stamp
from .study_feasibility import governed
from .wind_tunnel_cli import read_artifact
from .wind_tunnel_server import digest

STOPS = ("withdrawn", "non-start", "interrupted", "lost-contact")


def example():
    return dict(blocks=10, seconds=60, acceptance=.5, attendance=.9, retention=.9,
                setup_minutes=15, operator_minutes=10, cost_per_hour=0, limits=paired_review.thresholds())


def build(plan):
    require(set(plan) == set(example()) and type(plan["blocks"]) is int and 1 <= plan["blocks"] <= 10**6
            and type(plan["seconds"]) is int and 1 <= plan["seconds"] <= 3600
            and number(plan["acceptance"], low=1e-9, high=1)
            and all(number(plan[k], high=1) for k in ("attendance", "retention"))
            and all(number(plan[k]) for k in ("setup_minutes", "operator_minutes", "cost_per_hour")),
            "Supply bounded recruitment, time and cost assumptions.")
    governed(plan["limits"])
    blocks = plan["blocks"]
    people = 3 * blocks
    start = plan["attendance"]
    first_lock = start**people
    finish = first_lock * plan["retention"]
    complete = first_lock * plan["retention"]**3
    hours = people * (start * plan["setup_minutes"]/60 + 3*(start+finish)*plan["seconds"]/3600)
    operator = people * plan["operator_minutes"]/60
    return seal("study-operations", plan, {
        "reviewers": people, "distinct_days": people, "cases": blocks*9,
        "invitations_at_expected_acceptance": math.ceil(people / plan["acceptance"]),
        "full_review_hours": blocks*18*plan["seconds"]/3600,
        "expected_participant_hours_including_setup": hours, "operator_hours": operator,
        "expected_time_cost": (hours+operator)*plan["cost_per_hour"],
        "intact_blocks_expected": blocks*complete,
        "expected_incomplete_reviewers": people*(1-finish),
        "first_lock_probability": first_lock,
        "all_rounds_complete_probability": first_lock * plan["retention"]**people,
        "scope": "Independent attendance assumptions only. Any missing decision blocks v2 scoring."})


def verify(record):
    return reproduce(record, build(check(record, "study-operations")))


def partial(root, plan, eligible, phase, after=None):
    choices, hashes = {}, {}
    for batch, records in study_series.files(root, phase, plan):
        require(all(k in eligible and eligible[k]["batch"] == batch for k in records),
                "Unregistered or misplaced choice.")
        hashes[batch] = digest(records)
        choices.update(records)
    incremental.validate_intervals({"cases": eligible, "seconds": plan["seconds"]}, choices, after=after)
    return choices, hashes


async def interrupted(root):
    require(not any((root / name).exists() for name in ("final.json", "report.json"))
            and not any(root.glob("scores-*.json")), "Cannot close a finalized study as interrupted.")
    registration, roster = await study_series.registered(root, closeout=True)
    plan = registration["inputs"]
    eligible = {k: r for k, r in roster.items() if k not in registration["result"]["exclusions"]}
    stops = read_artifact(root / "stops.json")
    require(stops and set(stops) <= {r["user"] for r in eligible.values()}
            and all(v in STOPS for v in stops.values()), "Identify each stopped reviewer and disposition.")
    inputs = {"registration": registration["sha256"], "stops": digest(stops)}
    arms = {}
    if (root / "lock.json").exists():
        _, _, first, lock = await study_allocation.locked(root, closeout=True)
        inputs["lock"] = lock["sha256"]
        final, inputs["final"] = partial(root, plan, eligible, "final", stamp(lock["result"]["last_first_lock"]))
        assignment = lock["result"]["assignment"]
        for arm in incremental.ARMS:
            keys = {k for k, a in assignment.items() if a == arm}
            arms[arm] = {"assigned": len(keys), "missing_final": len(keys - final.keys())}
        missing = eligible.keys() - final.keys()
    else:
        require(not any(root.glob("final-*.json")), "Final choices require the original lock.")
        first, inputs["first"] = partial(root, plan, eligible, "first")
        for _, cases in study_series.population(root, registration):
            for key, case in cases.items():
                if key in first:
                    require(stamp(first[key]["opened_at"]) >= stamp(case["preset"]["result"]["cutoff"]),
                            "Review clock precedes the case cutoff.")
        final = {}
        missing = eligible.keys() - first.keys()
    require(all(eligible[k]["user"] in stops for k in missing), "Explain every incomplete reviewer.")
    require(all(stops.get(eligible[k]["user"]) != "non-start" for k in first),
            "A non-starter cannot have choices.")
    return study_series.receipt("interrupted", inputs, {
        "registered": plan["registered"], "excluded": len(roster)-len(eligible), "eligible": len(eligible),
        "stops": dict(Counter(stops.values())), "first_missing": len(eligible)-len(first),
        "final_missing": len(eligible)-len(final), "arms": arms, "contrasts": None,
        "status": "closed without outcome analysis"})


async def close(root):
    record = await interrupted(root)
    study_series.save(root / "interrupted.json", record)
    return record


async def verify_close(root):
    return reproduce(read_artifact(root / "interrupted.json"), await interrupted(root))

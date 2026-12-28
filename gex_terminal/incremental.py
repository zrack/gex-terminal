"""A distinct, operator-run three-arm protocol. Only the views go to a reviewer."""

from datetime import date, timedelta
import re
import math

from . import confluence, expected_move, paired_review, reactions, study_presets
from .offline_receipts import check, number, reproduce, require, seal, stamp
from .personal_baseline import pick
from .wind_tunnel_server import digest

ARMS = ("price", "price_em", "price_em_gamma")
CONTROL = "mirror final distance across spot on ES tick grid"
SELECTION = "all registered unseen ES days at preset cutoff, independent of gamma"


def register(plan):
    require(set(plan) == {"cases", "training", "seed", "origin", "limits", "seconds", "watch_budget", "evidence_sha256",
                          "selection", "control"} and plan["selection"] == SELECTION and plan["control"] == CONTROL
            and isinstance(plan["evidence_sha256"], str)
            and re.fullmatch("[a-f0-9]{64}", plan["evidence_sha256"])
            and plan["origin"] in ("synthetic", "authorized-history")
            and type(plan["seconds"]) is int and 1 <= plan["seconds"] <= 3600
            and type(plan["watch_budget"]) is int and plan["watch_budget"] == 1
            and isinstance(plan["seed"], str) and len(plan["seed"]) >= 16
            and 0 < len(plan["cases"]) <= 1000, "Register cases, allocation seed and fixed budgets.")
    paired_review.validate_limits(plan["limits"])
    seen, exclusions = set(), {}
    training = {date.fromisoformat(d) for d in plan["training"]}
    for key, case in sorted(plan["cases"].items()):
        require(isinstance(key, str) and re.fullmatch(r"C[0-9]{2,4}", key)
                and set(case) == {"user", "preset", "familiar"}
                and isinstance(case["user"], str) and case["user"].strip() and type(case["familiar"]) is bool,
                "Supply an opaque case ID (C plus 2–4 digits), reviewer and familiarity.")
        prefix = study_presets.verify(case["preset"])
        data = prefix["inputs"]
        require(data["origin"] == plan["origin"], "Keep synthetic and historical samples separate.")
        identity = case["user"], date.fromisoformat(data["day"])
        if identity[1] in training or case["familiar"]:
            exclusions[key] = "training or familiar"
        elif identity in seen:
            exclusions[key] = "repeat session"
        elif not prefix["result"]["eligible"]:
            exclusions[key] = "missing preset"
        seen.add(identity)
    return seal("incremental-plan", plan, {"exclusions": exclusions, "arms": list(ARMS)})


def checked_plan(record):
    plan = check(record, "incremental-plan")
    reproduce(record, register(plan))
    return plan


def price_chart(case, seconds):
    before, refs = case["preset"]["inputs"], case["preset"]["result"]
    cutoff = stamp(refs["cutoff"])
    return {"preset": before["preset"], "spot": refs["spot"], "references": refs["references"],
            "prices": [[(stamp(p["time"])-cutoff).total_seconds(), p["price"]] for p in before["prices"]],
            "seconds": seconds, "watches": 1}


def charts(record):
    plan = checked_plan(record)
    views = {}
    for key, case in sorted(plan["cases"].items()):
        if key in record["result"]["exclusions"]:
            continue
        views[key] = price_chart(case, plan["seconds"])
    return views


def choose(item, seconds):
    require(set(item) == {"price", "rationale", "locked_at", "opened_at"}
            and (stamp(item["locked_at"]) - stamp(item["opened_at"])).total_seconds() == seconds,
            "Each observation period must use the registered time.")
    pick({"id": "study", "price": item["price"], "rationale": item["rationale"]})


def validate_intervals(plan, choices, *, after=None):
    intervals = {}
    for key, item in choices.items():
        choose(item, plan["seconds"])
        start, end = stamp(item["opened_at"]), stamp(item["locked_at"])
        require(after is None or start >= after, "Second look precedes the last first lock.")
        user = plan["cases"][key]["user"]
        intervals.setdefault(user, []).append((start, end))
    for windows in intervals.values():
        windows.sort()
        require(all(left[1] <= right[0] for left, right in zip(windows, windows[1:])),
                "Reviewer observation periods overlap.")


def first(data):
    require(set(data) == {"plan", "choices"}, "Lock only price-first choices.")
    plan = checked_plan(data["plan"])
    views = charts(data["plan"])
    require(set(data["choices"]) == set(views), "Supply one Watch per eligible case.")
    validate_intervals(plan, data["choices"])
    strata = {}
    for key in sorted(views):
        user = plan["cases"][key]["user"]
        strata.setdefault((user, views[key]["preset"]), []).append(key)
    # Fixed private random seed, precommitted before the first choice. Do
    # not expose the order, seed or a remaining-arm count in the chart view.
    assignment = {}
    for stratum, keys in strata.items():
        def rank(value):
            return digest([plan["seed"], stratum, value])
        arms = sorted(ARMS, key=rank)
        for i, key in enumerate(sorted(keys, key=rank)):
            assignment[key] = arms[i % len(arms)]
    return seal("incremental-first", data, {"assignment": assignment})


def checked_first(record):
    return reproduce(record, first(check(record, "incremental-first")))


def map_view(record, case):
    if not record:
        return None
    original = expected_move.verify(record)
    d, r = original["inputs"], original["result"]
    prefix = case["preset"]
    if (r["scenario"] != "original" or r["projection_status"] != "available"
            or d["origin"] != prefix["inputs"]["origin"] or d["sessions"][0] != prefix["inputs"]["day"]
            or r["contract"] != prefix["inputs"]["contract"]
            or stamp(r["as_of"]) != stamp(prefix["result"]["cutoff"])
            or d["projection"]["es"] != prefix["result"]["spot"]):
        return None
    return r["maps"]["daily"]["es"]


async def second_chart(view, case, arm, evidence, first_price, origin):
    require(set(evidence) <= {"map", "confluence", "synthetic_gamma"}, "Unsupported reveal input.")
    view.update(arm=arm, first=first_price)
    if arm == "price":
        return view
    view["projected"] = map_view(evidence.get("map"), case)
    if arm == "price_em_gamma":
        view["gamma"] = None
        if not view["projected"]:
            return view
        if evidence.get("confluence"):
            c = await confluence.verify(evidence["confluence"])
            if (c["inputs"]["map"]["sha256"] == evidence["map"]["sha256"]
                    and c["inputs"]["horizon"] == "daily" and not c["result"]["unavailable"]):
                view["gamma"] = [{k: row[k] for k in ("role", "price", "model", "sign")}
                                 for row in c["result"]["levels"]
                                 if row["family"] == "native ES gamma" and row["status"] == "aligned"]
        elif origin == "synthetic" and evidence.get("synthetic_gamma"):
            g = evidence["synthetic_gamma"]
            if (g["contract"] == case["preset"]["inputs"]["contract"]
                    and stamp(g["at"]) == stamp(case["preset"]["result"]["cutoff"])
                    and number(g["wall"], low=.25)):
                view["gamma"] = [{"model": "synthetic raw volume", "role": "gamma_wall", "price": g["wall"]}]
    return view


async def reveal(data):
    require(set(data) == {"first", "evidence"}, "Keep future observations out of the second look.")
    locked = checked_first(data["first"])
    plan_record = locked["inputs"]["plan"]
    plan = plan_record["inputs"]
    views = charts(plan_record)
    require(digest(data["evidence"]) == plan["evidence_sha256"],
            "The evidence file differs from the registered inputs.")
    require(set(data["evidence"]) <= set(views), "Unknown assignment.")
    for key, arm in locked["result"]["assignment"].items():
        case = plan["cases"][key]
        evidence = data["evidence"].get(key, {})
        await second_chart(views[key], case, arm, evidence, locked["inputs"]["choices"][key]["price"],
                           plan["origin"])
    return seal("incremental-reveal", data, {"views": views})


async def checked_reveal(record):
    return reproduce(record, await reveal(check(record, "incremental-reveal")))


async def reviewer_view(record, reviewer=None):
    if record.get("schema") == "gex-terminal.incremental-plan.v1":
        views = charts(record)
        plan = record["inputs"]
    else:
        views = (await checked_reveal(record))["result"]["views"]
        plan = record["inputs"]["first"]["inputs"]["plan"]["inputs"]
    owners = {key: case["user"] for key, case in plan["cases"].items()}
    users = set(owners.values())
    if reviewer is None and len(users) == 1:
        reviewer = next(iter(users))
    require(reviewer in users, "Select a registered reviewer with --reviewer.")
    return {key: view for key, view in views.items() if owners[key] == reviewer}


async def final(data):
    require(set(data) == {"reveal", "choices"}, "Lock final Watches before scoring.")
    shown = await checked_reveal(data["reveal"])
    views = shown["result"]["views"]
    require(set(data["choices"]) == set(views), "A final choice is required for every assigned case.")
    prior = shown["inputs"]["first"]["inputs"]
    last_lock = max((stamp(c["locked_at"]) for c in prior["choices"].values()), default=None)
    validate_intervals(prior["plan"]["inputs"], data["choices"], after=last_lock)
    return seal("incremental-final", data, {"locked": len(views)})


def score(case, view, first_pick, last_pick, path):
    prefix = case["preset"]
    start = stamp(prefix["result"]["cutoff"])
    prices, reason = reactions.path(path, prefix["inputs"]["contract"], start, start+timedelta(minutes=30))
    if not view.get("projected", True) or not view.get("gamma", True):
        reason = "missing assigned evidence"
    a, b, spot = first_pick["price"], last_pick["price"], view["spot"]
    candidates = [x for x in view["references"].values() if x is not None] + [a]
    nearest = min(candidates, key=lambda x: (abs(x-spot), x))
    control = math.floor((2*spot-b)*4+.5)/4

    def hit(target):
        return None if reason or target <= 0 else any(abs(price-target) <= .25 for _, price in prices)

    return {"user": case["user"], "day": prefix["inputs"]["day"], "arm": view["arm"],
            "first": a, "final": b, "first_distance": abs(a-spot), "final_distance": abs(b-spot),
            "first_visit": hit(a), "final_visit": hit(b), "nearest": nearest, "nearest_visit": hit(nearest),
            "control": control, "control_visit": hit(control), "unknown": reason,
            "delta": None if reason else int(hit(b))-int(hit(a))}


async def build(data):
    require(set(data) == {"final", "paths"}, "Score only previously locked choices.")
    locked = reproduce(data["final"], await final(check(data["final"], "incremental-final")))["inputs"]
    shown = locked["reveal"]
    before = shown["inputs"]["first"]["inputs"]
    plan = before["plan"]["inputs"]
    views = shown["result"]["views"]
    require(set(data["paths"]) <= set(views), "Unexpected observation path.")
    cases, groups = {}, {}
    for key, view in views.items():
        cases[key] = score(plan["cases"][key], view, before["choices"][key],
                           locked["choices"][key], data["paths"].get(key))
        groups.setdefault(view["preset"], []).append(cases[key])
    return seal("incremental", data, {"registered": len(plan["cases"]), "cases": cases,
        "exclusions": before["plan"]["result"]["exclusions"],
        "groups": {k: paired_review.summarize(v, ARMS, plan["limits"]) for k, v in groups.items()},
        "scope": "Observed visits only. Execution costs require independent registration."})


async def verify(record):
    return reproduce(record, await build(check(record, "incremental")))


async def example():
    """Operator fixture. The price assignment never inspects the evidence or path."""
    cases, initial, revised, evidence, paths = {}, {}, {}, {}, {}
    plan = {"cases": cases, "training": ["2026-08-14"], "origin": "synthetic",
            "limits": paired_review.thresholds(), "seed": "frozen-practice-12F", "seconds": 60,
            "watch_budget": 1, "selection": SELECTION, "control": CONTROL}
    for i in range(12):
        key = f"C{i:02}"
        day = date(2026, 8, 24) + timedelta(days=(i//5)*7+i%5)
        raw = study_presets.example(day.isoformat())
        prefix = study_presets.build(raw)
        cases[key] = {"user": "practice", "preset": prefix, "familiar": False}
        cutoff = prefix["result"]["cutoff"]
        start = stamp(cutoff)
        review = stamp("2026-09-09T15:00:00Z") + timedelta(minutes=i)

        def choice(price, offset):
            return {"price": price, "rationale": "Synthetic comparison",
                    "opened_at": (review + timedelta(minutes=offset)).isoformat(),
                    "locked_at": (review + timedelta(minutes=offset+1)).isoformat()}
        initial[key] = choice(6001, 0)
        revised[key] = choice(6001 if i % 4 == 0 else 6003, 12)
        close = (day - timedelta(days=3 if not day.weekday() else 1)).isoformat() + "T20:00:00Z"
        m = {**expected_move.example(), "calendar": "Synthetic one-day week", "sessions": [day.isoformat()],
             "prior_close": close, "cutoff": close, "anchor_at": close, "vol_at": close,
             "projection": expected_move.projection_input("ESU26", cutoff, prefix["result"]["spot"], 5970)}
        evidence[key] = {"map": expected_move.build(m),
                         "synthetic_gamma": {"contract": "ESU26", "at": cutoff, "wall": 6003}}
        paths[key] = reactions.observations(start, "ESU26", [6000, (6000, 6003, 6001, 6004)[i%4]] + [6000]*4)
    cases["C12"] = {**cases["C00"], "familiar": True}
    cases["C13"] = cases["C01"]
    # Missing evidence is part of the population before any assignment.
    del evidence["C11"]
    plan["evidence_sha256"] = digest(evidence)
    registration = register(plan)
    locked = first({"plan": registration, "choices": initial})
    paths["C07"].pop(2)
    shown = await reveal({"first": locked, "evidence": evidence})
    return {"final": await final({"reveal": shown, "choices": revised}), "paths": paths}

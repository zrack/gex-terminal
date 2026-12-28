"""Private, bounded 12F v2 files. Rebuild every stage from pinned inputs."""

from collections import defaultdict
from datetime import date
import re

from . import confluence, incremental, paired_review, study_presets
from .offline_receipts import number, reproduce, require, stamp
from .study_feasibility import governed
from .wind_tunnel_cli import emit_artifact, read_artifact
from .wind_tunnel_server import MAX_JSON_BYTES, canonical_bytes, digest

STOP = "all registered eligible cases, one analysis after final lock"
DESIGN = "randomized 3x3 blocks, exclude incomplete blocks before allocation"
FIELDS = {"study_id", "origin", "preset", "limits", "seed", "seconds", "watch_budget",
          "selection", "control", "stopping", "design", "reserved_days", "protocol_sha256",
          "batch_count", "registered"}


def receipt(stage, inputs, result):
    body = {"schema": f"gex-terminal.series-{stage}.v2", "inputs": inputs, "result": result}
    return {**body, "sha256": digest(body)}


def save(path, record):
    require(len(canonical_bytes(record)) < MAX_JSON_BYTES, "Reduce the batch size before registration.")
    emit_artifact(record, path)


def batch_ids(plan):
    return [f"{i:06d}" for i in range(1, plan["batch_count"] + 1)]


def files(root, kind, plan):
    expected = {f"{kind}-{i}.json" for i in batch_ids(plan)}
    require({p.name for p in root.glob(f"{kind}-*.json")} == expected,
            f"Missing or unexpected {kind} batch.")
    for i in batch_ids(plan):
        yield i, read_artifact(root / f"{kind}-{i}.json")


def validate_plan(p):
    require(set(p) == FIELDS and p["origin"] in ("synthetic", "authorized-history")
            and p["preset"] in study_presets.PRESETS and p["stopping"] == STOP
            and p["design"] == DESIGN and p["selection"] == incremental.SELECTION
            and p["control"] == incremental.CONTROL and type(p["watch_budget"]) is int
            and p["watch_budget"] == 1 and type(p["seconds"]) is int and 1 <= p["seconds"] <= 3600
            and isinstance(p["seed"], str) and len(p["seed"].strip()) >= 16
            and isinstance(p["study_id"], str) and p["study_id"].strip()
            and re.fullmatch("[0-9a-f]{64}", p["protocol_sha256"])
            and type(p["batch_count"]) is int and 1 <= p["batch_count"] <= 999999
            and type(p["registered"]) is int and p["batch_count"] <= p["registered"] <= 1000*p["batch_count"],
            "Register the complete fixed population, protocol, design and budgets.")
    governed(p["limits"])
    days = p["reserved_days"]
    require(isinstance(days, list) and len(set(days)) == len(days)
            and all(date.fromisoformat(d).isoformat() == d for d in days),
            "Supply distinct reserved dates in YYYY-MM-DD form.")


def original_fields(data):
    require(set(data) == {"projection", "source", "origin", "calendar", "short_sessions",
                          "sessions", "prior_close", "cutoff", "anchor", "anchor_at", "vol_percent", "vol_at"}
            and set(data["projection"]) == {"contract", "es_contract", "as_of", "active_on",
                                            "es", "es_at", "spx", "spx_at"},
            "Only original map inputs are permitted in a population.")


async def validate_evidence(case, origin):
    evidence = case["evidence"]
    require(isinstance(evidence, dict) and set(evidence) <= {"map", "confluence", "synthetic_gamma"}
            and not ("synthetic_gamma" in evidence and "confluence" in evidence),
            "Use only frozen second-look evidence.")
    if not evidence:
        return
    require(incremental.map_view(evidence.get("map"), case),
            "Use an aligned original map or register missing evidence.")
    original_fields(evidence["map"]["inputs"])
    if "confluence" in evidence:
        c = await confluence.verify(evidence["confluence"])
        inputs = c["inputs"]
        require(set(inputs) == {"map", "agreement", "contract", "contract_checkpoint", "horizon",
                                "tolerance_ticks", "observations"}, "Unexpected confluence field.")
        cutoff = stamp(case["preset"]["result"]["cutoff"])
        for item in inputs["observations"]:
            require(set(item) <= {"family", "price", "source", "contract", "as_of", "role", "complete"}
                    and stamp(item.get("as_of")) <= cutoff
                    and isinstance(item.get("role", ""), str) and type(item.get("complete", False)) is bool
                    and (item.get("price") is None or number(item["price"], low=.01))
                    and isinstance(item.get("contract"), str), "Invalid or future observation.")
        require(inputs["map"]["sha256"] == evidence["map"]["sha256"] and inputs["horizon"] == "daily"
                and not c["result"]["unavailable"] and stamp(c["result"]["as_of"]) == cutoff,
                "Supply aligned confluence or register only the map.")
    if "synthetic_gamma" in evidence:
        g = evidence["synthetic_gamma"]
        prefix = case["preset"]
        require(origin == "synthetic" and isinstance(g, dict) and set(g) == {"contract", "at", "wall"}
                and g["contract"] == prefix["inputs"]["contract"]
                and stamp(g["at"]) == stamp(prefix["result"]["cutoff"]) and number(g["wall"], low=.25),
                "Synthetic gamma requires a matching practice case.")


async def inventory(root):
    p = read_artifact(root / "plan.json")
    validate_plan(p)
    batches, roster, exclusions = {}, {}, {}
    blocks, shared = defaultdict(list), {}
    seen, reserved = set(), set(p["reserved_days"])
    for batch, rows in files(root, "population", p):
        require(0 < len(rows) <= 1000, "Each population batch needs 1 to 1,000 rows.")
        batches[batch] = digest(rows)
        for key, case in sorted(rows.items()):
            require(re.fullmatch("C[0-9]{8}", key) and 1 <= int(key[1:]) <= p["registered"]
                    and key not in roster and isinstance(case, dict)
                    and set(case) == {"user", "block", "preset", "familiar", "evidence"}
                    and re.fullmatch("R[0-9]{8}", case["user"]) and re.fullmatch("B[0-9]{8}", case["block"])
                    and type(case["familiar"]) is bool, "Require distinct opaque case IDs and known fields.")
            prefix = study_presets.verify(case["preset"])
            d = prefix["inputs"]
            day, user = d["day"], case["user"]
            require(isinstance(d["source"], str) and d["source"].strip()
                    and d["origin"] == p["origin"] and d["preset"] == p["preset"]
                    and date.fromisoformat(day).isoformat() == day and (user, day) not in seen,
                    "Mixed population or repeated reviewer/session.")
            seen.add((user, day))
            await validate_evidence(case, p["origin"])
            # Only the personal reference may differ between views of one market day.
            identity = digest([{**d, "personal": None}, case["evidence"]])
            require(shared.setdefault(day, identity) == identity, "Conflicting market evidence on a shared date.")
            roster[key] = {"day": day, "user": user, "block": case["block"], "batch": batch}
            blocks[case["block"]].append(key)
            if day in reserved:
                exclusions[key] = "reserved session"
            elif case["familiar"]:
                exclusions[key] = "familiar"
            elif not prefix["result"]["eligible"]:
                exclusions[key] = "missing preset"
    require(len(roster) == p["registered"], "Population differs from the fixed registration count.")
    for keys in blocks.values():
        require(len(keys) == 9 and all(len({roster[k][field] for k in keys}) == 3 for field in ("day", "user")),
                "Register each full three-reviewer by three-date block.")
        if any(k in exclusions for k in keys):
            for k in keys:
                exclusions.setdefault(k, "incomplete eligible block")
    return receipt("registration", p, {"batches": batches, "exclusions": exclusions,
                                       "eligible": len(roster)-len(exclusions)}), roster


async def register(root):
    record, _ = await inventory(root)
    save(root / "registration.json", record)
    return record


async def registered(root, *, closeout=False):
    require(closeout or not any((root / name).exists() for name in ("stops.json", "interrupted.json")),
            "Study stopped. Only interruption accounting is available.")
    original = read_artifact(root / "registration.json")
    rebuilt, roster = await inventory(root)
    return reproduce(original, rebuilt), roster


def population(root, registration):
    for batch, cases in files(root, "population", registration["inputs"]):
        require(digest(cases) == registration["result"]["batches"][batch], "Population changed after registration.")
        yield batch, {k: v for k, v in cases.items() if k not in registration["result"]["exclusions"]}


def example_plan():
    return dict(study_id="practice", origin="synthetic", preset="opening",
                limits=paired_review.thresholds(), seed="offline-series-practice", seconds=60,
                watch_budget=1, selection=incremental.SELECTION, control=incremental.CONTROL,
                stopping=STOP, design=DESIGN, reserved_days=[], protocol_sha256=digest("practice"),
                batch_count=2, registered=9)


async def example(root):
    """Synthetic population only. No choice or observation path files."""
    fixture = await incremental.example()
    reveal = fixture["final"]["inputs"]["reveal"]["inputs"]
    original = reveal["first"]["inputs"]["plan"]["inputs"]["cases"]
    plan = example_plan()
    rows = {}
    for i in range(9):
        source = f"C{i % 3:02d}"
        rows[f"C{i+1:08d}"] = {**original[source], "user": f"R{1+i//3:08d}", "block": "B00000001",
                              "evidence": reveal["evidence"][source]}
    save(root / "plan.json", plan)
    save(root / "population-000001.json", dict(list(rows.items())[:4]))
    save(root / "population-000002.json", dict(list(rows.items())[4:]))

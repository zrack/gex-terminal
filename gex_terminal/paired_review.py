"""Read-only grouped analysis of personal Watches. No mutation of ledger scoring."""

from collections import Counter, defaultdict

import math
import tempfile

from .decision_ledger import _row
from .ledger_io import SCHEMA, export_records
from .offline_receipts import check, number, reproduce, require, seal, stamp
from .personal_baseline import Baselines, validate_record
from .study_presets import PACIFIC, PRESETS
from .wind_tunnel_server import digest
from .workspace_history import History


def thresholds():
    return {"min_per_arm": 30, "coverage": .95, "max_half_width": .1, "useful_difference": .05}


def validate_limits(limits):
    require(set(limits) == set(thresholds()) and type(limits["min_per_arm"]) is int
            and limits["min_per_arm"] >= 2 and all(number(limits[k], low=1e-9, high=1)
            for k in ("coverage", "max_half_width", "useful_difference")), "Invalid study thresholds.")


def register(limits):
    validate_limits(limits)
    return seal("paired-plan", limits, {"arms": ["chart", "gamma"], "window_minutes": 30,
                                      "unit": "change in visits", "presets": list(PRESETS)})


def summarize(rows, arms, limits):
    """Bound the mean of [-1,1] changes with independent trader/day components."""
    validate_limits(limits)
    counts = {}
    for arm in arms:
        group = [r for r in rows if r["arm"] == arm]
        scored = [r for r in group if r["delta"] is not None]
        n = len(scored)
        # Merge observations linked by either trader or date. Independence is
        # assumed only between components, never inside one person's ledger.
        parent = {}

        def root(x):
            while parent.setdefault(x, x) != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for row in scored:
            parent[root(("user", row["user"]))] = root(("day", row["day"]))
        sizes = Counter(root(("day", r["day"])) for r in scored)
        half = math.sqrt(2 * math.log(40 * len(arms)) * sum((v/n)**2 for v in sizes.values())) if n else None
        coverage = n / len(group) if group else None
        adequate = (n >= limits["min_per_arm"] and coverage >= limits["coverage"]
                    and half <= limits["max_half_width"])
        counts[arm] = {
            "assigned": len(group), "scored": n, "unknown": len(group)-n, "coverage": coverage,
            "gains": sum(r["delta"] == 1 for r in scored), "losses": sum(r["delta"] == -1 for r in scored),
            "ties": sum(r["delta"] == 0 for r in scored),
            "unchanged": sum(r["first"] == r["final"] for r in scored),
            "components": len(sizes), "half_width": half,
            "mean_change": sum(r["delta"] for r in scored)/n if adequate else None,
        }
    contrasts = {}
    for left, right in zip(arms, arms[1:]):
        a, b = counts[left], counts[right]
        estimate = None
        if a["mean_change"] is not None and b["mean_change"] is not None:
            half = a["half_width"] + b["half_width"]
            if half <= limits["max_half_width"]:
                diff = b["mean_change"] - a["mean_change"]
                estimate = {"difference": diff, "interval": [diff-half, diff+half],
                            "clears_useful_difference": diff-half >= limits["useful_difference"]}
        contrasts[right + " minus " + left] = estimate
    return {"arms": counts, "contrasts": contrasts}


async def example():
    with tempfile.TemporaryDirectory() as tmp:
        history = History(tmp)
        api = Baselines(history, {})
        try:
            key = (await api.start({"capture": None, "cutoff": ""}))["id"]
            for stage, watch in (("first", 5000), ("final", 5010)):
                await api.submit(stage, {"id": key, "price": watch, "rationale": "Synthetic practice"})
            return {"plan": register(thresholds()), "ledger": export_records(history)}
        finally:
            api.close()
            history.close()


def build(data):
    limits = check(data["plan"], "paired-plan")
    reproduce(data["plan"], register(limits))
    bundle = data["ledger"]
    require(bundle["schema"] == SCHEMA and digest({k: v for k, v in bundle.items() if k != "sha256"})
            == bundle["sha256"], "Damaged ledger export.")
    seen, groups, exclusions = set(), defaultdict(list), []
    records = [x["receipt"] for x in bundle["records"]]
    for rec in records:
        validate_record(rec)
    for rec in sorted(records, key=lambda r: (stamp(r["first"]["locked_at"]), r["id"])):
        row = _row(rec)
        key = row["symbol"], row["synthetic"], row["session_day"]
        local = stamp(row["cutoff"]).astimezone(PACIFIC)
        preset = next((k for k, t in PRESETS.items() if t == local.time()), None)
        reason = "repeat" if key in seen else None
        seen.add(key)
        if reason or not preset or row["symbol"] != "ES":
            exclusions.append({"id": row["id"], "reason": reason or "outside presets"})
            continue
        chart = rec["chart"]
        required = {"or30_high", "or30_low"} if preset == "opening" else {"ema8"}
        if not required <= {x["id"] for x in chart["levels"]}:
            exclusions.append({"id": row["id"], "reason": "incomplete preset"})
            continue
        groups[("practice" if row["synthetic"] else "history") + "/" + preset].append({
            **row, "user": "personal", "day": row["session_day"],
            "first_distance": abs(row["first"] - chart["spot"]),
            "final_distance": abs(row["final"] - chart["spot"]),
            "nearest": rec["outcome"]["closest"]["price"]})
    return seal("paired", data, {"pending": bundle["pending_excluded"], "exclusions": exclusions,
        "groups": {k: {"rows": v, **summarize(v, ["chart", "gamma"], limits)} for k, v in groups.items()}})


def verify(record):
    return reproduce(record, build(check(record, "paired")))

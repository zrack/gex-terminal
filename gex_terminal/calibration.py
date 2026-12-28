"""Original ES projection calibration. Population and scoring are separate operations."""

from collections import defaultdict
from datetime import date, datetime, time, timedelta
import math

from . import expected_move as em, reactions
from .offline_receipts import check, number, reproduce, require, seal, stamp


def register(data):
    require(set(data) == {"origin", "cases", "vol_cut", "gap_em_cut", "reaction", "calendar"}
            and data["origin"] in ("synthetic", "authorized-history") and data["calendar"]
            and number(data["vol_cut"], low=.01) and number(data["gap_em_cut"], low=.01)
            and 0 < len(data["cases"]) <= 1000, "Register population and segmentation thresholds.")
    reactions.validate(data["reaction"], crossing=True)
    identities, eligible = set(), {}
    for case in data["cases"]:
        require(set(case) == {"id", "map", "horizon", "day", "contract"}
                and isinstance(case["id"], str) and case["id"].strip()
                and case["id"] not in eligible and case["horizon"] in ("daily", "weekly"),
                "Supply distinct cases with original maps.")
        day = date.fromisoformat(case["day"])
        key = (case["horizon"], day if case["horizon"] == "daily" else day.isocalendar()[:2])
        require(key not in identities, "Duplicate horizon in the registered population.")
        identities.add(key)
        reason = "missing map"
        if case["map"] is not None:
            receipt = em.verify(case["map"])
            source, result = receipt["inputs"], receipt["result"]
            require(result["scenario"] == "original", "A re-anchor cannot enter original calibration.")
            require(source["origin"] == data["origin"] and source["calendar"] == data["calendar"]
                    and source["sessions"][0] == case["day"], "Map population or session mismatch.")
            reason = result["projection_status"]
            if reason == "available":
                if result["contract"] != case["contract"]:
                    reason = "contract mismatch"
                elif stamp(result["as_of"]) != stamp(source["prior_close"]):
                    reason = "projection not frozen at prior close"
                else:
                    reason = None
        eligible[case["id"]] = reason
    return seal("calibration-plan", data, {"exclusions": eligible, "touch": "at or beyond",
                                           "close": "inclusive", "max_gap_seconds": 300})


def window(day, short):
    d = date.fromisoformat(day)
    return (datetime.combine(d, time(9, 30), em.EASTERN),
            datetime.combine(d, time(13 if short else 16), em.EASTERN))


def score(case, sessions, rule, observed):
    inputs, result = case["map"]["inputs"], case["map"]["result"]
    m = result["maps"][case["horizon"]]
    levels, paths = m["es"], []
    days = inputs["sessions"][:m["n"]]
    if not isinstance(sessions, dict) or set(sessions) != set(days):
        return {"unknown": "missing or unexpected sessions"}
    for day in days:
        start, close = window(day, day in inputs["short_sessions"])
        points, error = reactions.path(sessions[day], case["contract"], start, close, include_start=True)
        if error or points[0][0] != start:
            return {"unknown": error or "missing open"}
        key = (case["contract"], day)
        require(observed.setdefault(key, points) == points,
                "Conflicting complete paths for the same contract and session.")
        paths.append(points)
    prices = [p for session in paths for _, p in session]
    low, high = levels["lower_wall"], levels["upper_wall"]
    edges = {}
    for role, level in levels.items():
        if role == "anchor":
            continue
        direction = 1 if role.startswith("upper") else -1
        for points in paths:
            response = reactions.measure(points, level, direction, rule, crossing=True)
            if response["status"] != "no touch":
                break
        breached = reentered = False
        for price in prices:
            offset = direction * (price - level)
            if offset > 0:
                breached = True
            elif breached:
                reentered = True
        edges[role] = {"touch": response["status"] != "no touch", "first_reaction": response,
                       "breach": breached, "reentry": reentered}
    return {"unknown": None, "close_inside": low <= prices[-1] <= high,
            "edges": edges, "max_excursion_em": max(abs(p-levels["anchor"]) for p in prices) / m["em"],
            "gap_em": (prices[0] - levels["anchor"]) / m["em"]}


def summarize(rows):
    scored = [r for r in rows if not r["unknown"]]
    n = len(scored)
    k = sum(r["close_inside"] for r in scored)
    interval = None
    if n:
        # Wilson reference for the descriptive binary close measure.
        z = 1.96
        center = (k + z*z/2) / (n + z*z)
        half = z * math.sqrt(k*(1-k/n) + z*z/4) / (n + z*z)
        interval = [max(0, center-half), min(1, center+half)]
    return {"registered": len(rows), "scored": n, "coverage": n/len(rows),
            "inside": k, "outside": n-k, "close_wilson_95": interval,
            "touches": {role: sum(r["edges"][role]["touch"] for r in scored)
                        for role in em.LEVELS if role != "anchor"}}


def build(data):
    require(set(data) == {"plan", "paths"}, "Score only the registered maps and later paths.")
    plan = check(data["plan"], "calibration-plan")
    invalid = reproduce(data["plan"], register(plan))["result"]["exclusions"]
    require(set(data["paths"]) <= set(invalid), "Unregistered path.")
    observed = {}
    outcomes, strata, horizons = {}, defaultdict(list), defaultdict(list)
    for case in plan["cases"]:
        key, horizon = case["id"], case["horizon"]
        row = {"unknown": invalid[key]} if invalid[key] else score(
            case, data["paths"].get(key), plan["reaction"], observed)
        vol = None if not case["map"] else case["map"]["inputs"].get("vol_percent")
        bucket = "unknown" if not number(vol, low=.01) else "high" if vol >= plan["vol_cut"] else "low"
        gap = "unknown" if row["unknown"] else "large" if abs(row["gap_em"]) >= plan["gap_em_cut"] else "small"
        outcomes[key] = row
        strata[f"{horizon}/{bucket}/{gap}"].append(row)
        horizons[horizon].append(row)
    return seal("calibration", data, {"cases": outcomes, "measure": "ES price coverage only",
        "strata": {k: summarize(v) for k, v in strata.items()},
        "horizons": {k: summarize(v) for k, v in horizons.items()}})


def verify(record):
    return reproduce(record, build(check(record, "calibration")))


def example():
    d = em.example()
    d["sessions"].pop()
    d["vol_percent"] = math.sqrt(252)
    original = em.build(d)
    cases = [{"id": h, "day": d["sessions"][0], "horizon": h, "map": original, "contract": "ESU26"}
             for h in ("daily", "weekly")]
    cases.append({**cases[0], "id": "missing", "day": "2026-08-25", "map": None})
    plan = register({"cases": cases, "vol_cut": 18, "gap_em_cut": .5,
                     "reaction": {**reactions.rules(), "first_touch": "at or beyond"},
                     "calendar": d["calendar"], "origin": "synthetic"})
    paths = {}
    for day in d["sessions"]:
        start, _ = window(day, False)
        values = [6025, 6085, 6089, 6086, 5965, 5970] + [6025] * 73
        paths[day] = reactions.observations(start - timedelta(minutes=5), "ESU26", values)
    return {"plan": plan, "paths": {"daily": {d["sessions"][0]: paths[d["sessions"][0]]}, "weekly": paths}}

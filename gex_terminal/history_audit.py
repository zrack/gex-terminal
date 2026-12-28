"""12E.1 preflight of declared sources, map availability and label clocks only."""

from datetime import date, timedelta
import re

from . import calibration, expected_move
from .offline_receipts import check, reproduce, require, seal, stamp
from .wind_tunnel_server import digest

SOURCES = ("spx", "volatility", "es", "calendar", "contract")
CLOCKS = ("anchor", "volatility", "spx", "es", "calendar", "contract")
REQUIRED = ("historical_research", "retention", "non_display", "derived_display", "termination_terms")
OTHER = ("external_distribution", "support_access")


def example():
    fixture = calibration.example()
    plan = fixture["plan"]
    sessions = {day: {"contract": points[0]["contract"], "times": [x["time"] for x in points]}
                for day, points in fixture["paths"]["weekly"].items()}
    close = "2026-08-21T20:00:00Z"
    return {"plan": plan,
            "sources": {s: {"source_sha256": digest(["fixture", s]), "terms_sha256": digest(["example", s]),
                            "uses": {**dict.fromkeys(REQUIRED, "allowed"), **dict.fromkeys(OTHER, "unknown")}}
                        for s in SOURCES},
            "splits": {k: "calibration" for k in ("daily", "weekly", "missing")},
            "availability": {k: dict.fromkeys(CLOCKS, close if k != "missing" else None)
                             for k in ("daily", "weekly", "missing")}, "sessions": sessions}


def rights(sources):
    require(isinstance(sources, dict) and set(sources) == set(SOURCES), "Supply every source declaration.")
    blockers = []
    for name, source in sorted(sources.items()):
        require(isinstance(source, dict) and set(source) == {"source_sha256", "terms_sha256", "uses"}
                and isinstance(source["uses"], dict) and set(source["uses"]) == set(REQUIRED + OTHER)
                and all(v in ("allowed", "denied", "unknown") for v in source["uses"].values()),
                "Classify rights separately for each use.")
        for key in ("source_sha256", "terms_sha256"):
            if source[key] is None:
                blockers.append(name + "/" + key)
            else:
                require(isinstance(source[key], str) and re.fullmatch("[0-9a-f]{64}", source[key]),
                        "Use a SHA-256 identifier or null.")
        blockers.extend(name + "/" + use for use in REQUIRED if source["uses"][use] != "allowed")
    return blockers


def session_issue(day, record, contract, short):
    if record is None:
        return "missing session"
    require(isinstance(record, dict) and set(record) == {"contract", "times"}
            and isinstance(record["contract"], str)
            and isinstance(record["times"], list)
            and all(t is None or isinstance(t, str) for t in record["times"]), "Supply only the contract and observation timestamps.")
    if record["contract"] != contract:
        return "contract mismatch"
    start, end = calibration.window(day, short)
    try:
        times = [stamp(t) for t in record["times"]]
    except (ValueError, OverflowError):
        return "invalid observation clock"
    if not times or times[0] != start or times[-1] != end:
        return "missing session endpoint"
    if any(b <= a or b-a > timedelta(minutes=5) for a, b in zip(times, times[1:])):
        return "unordered path or gap"
    return None


def validate_prints(data, observed):
    fields = expected_move.example()
    for field in ("sessions", "short_sessions"):
        values = data[field]
        require(isinstance(values, list) and all(isinstance(v, str) and date.fromisoformat(v).isoformat() == v
                                                 for v in values) and len(set(values)) == len(values),
                "Supply a list of distinct canonical calendar dates.")
    projection = data.get("projection")
    require(set(data) <= set(fields) and (projection is None or isinstance(projection, dict)),
            "Unexpected original map field.")
    projection = projection or {}
    require(set(projection) <= set(fields["projection"]), "Unexpected projection field.")
    for source, numeric in ((data, ("anchor", "vol_percent")), (projection, ("es", "spx"))):
        for k, v in source.items():
            if k in ("projection", "sessions", "short_sessions"):
                continue
            require(v is None or (type(v) in (int, float) if k in numeric else isinstance(v, str)),
                    "Use only scalar market inputs.")
    for instrument, contract, value, instant in (
            ("spx", None, data.get("anchor"), data.get("anchor_at")),
            ("volatility", None, data.get("vol_percent"), data.get("vol_at")),
            ("spx", None, projection.get("spx"), projection.get("spx_at")),
            ("es", projection.get("es_contract"), projection.get("es"), projection.get("es_at"))):
        if value is not None and instant:
            identity = instrument, contract, stamp(instant)
            require(observed.setdefault(identity, value) == value, "Conflicting shared observation.")


def clock_issues(data, known):
    cutoff = stamp(data["prior_close"])
    projection = data.get("projection") or {}
    events = {"anchor": data.get("anchor_at"), "volatility": data.get("vol_at"),
              "spx": projection.get("spx_at"), "es": projection.get("es_at")}
    for key in CLOCKS:
        try:
            when = stamp(known[key])
            if when > cutoff:
                yield "late " + key
            elif key in events and when < stamp(events[key]):
                yield "availability precedes " + key
        except (ValueError, OverflowError):
            yield "unknown " + key


def build(data):
    require(set(data) == {"plan", "sources", "splits", "availability", "sessions"},
            "Audit the plan and metadata only.")
    blockers = rights(data["sources"])
    plan = check(data["plan"], "calibration-plan")
    require(isinstance(plan["calendar"], str), "Supply a calendar identifier.")
    observed = {}
    invalid = reproduce(data["plan"], calibration.register(plan))["result"]["exclusions"]
    require(all(isinstance(data[k], dict) for k in ("splits", "availability", "sessions"))
            and set(data["splits"]) == set(data["availability"]) == set(invalid),
            "Retain every registered case and its split.")
    cases, splits, schedules, complete = {}, {}, {}, set()
    for case in plan["cases"]:
        key, original = case["id"], case["map"]
        split, known = data["splits"][key], data["availability"][key]
        require(split in ("train", "calibration", "test") and isinstance(known, dict)
                and set(known) == set(CLOCKS) and all(t is None or isinstance(t, str) for t in known.values())
                and isinstance(case["contract"], str), "Declare split and all input availability clocks.")
        days, issues, basis = [case["day"]], [], None
        if invalid[key]:
            issues.append(invalid[key])
        if original is not None:
            source = original["inputs"]
            validate_prints(source, observed)
            days = source["sessions"] if case["horizon"] == "weekly" else source["sessions"][:1]
            issues.extend(clock_issues(source, known))
            if invalid[key] is None:
                basis = original["result"]["basis"]
            for day in days:
                short = day in source["short_sessions"]
                require(schedules.setdefault(day, short) == short, "Inconsistent session calendar.")
                problem = session_issue(day, data["sessions"].get(day), case["contract"], short)
                if problem:
                    issues.append(problem)
        for day in days:
            require(date.fromisoformat(day).isoformat() == day and splits.setdefault(day, split) == split,
                    "Use distinct canonical session dates across splits.")
        if not issues:
            complete.update(days)
        cases[key] = {"horizon": case["horizon"], "split": split, "contract": case["contract"],
                      "days": days, "basis": basis, "issues": sorted(set(issues))}
    require(set(data["sessions"]) <= set(schedules), "Unexpected session metadata.")
    horizons = {}
    for h in ("daily", "weekly"):
        rows = [row for row in cases.values() if row["horizon"] == h]
        n = sum(not row["issues"] for row in rows)
        horizons[h] = {"registered": len(rows), "complete": n, "coverage": n/len(rows) if rows else None}
    return seal("history-audit", data, {
        "origin": plan["origin"], "cases": cases, "horizons": horizons, "rights_blockers": blockers,
        "distinct_complete_dates": len(complete), "first_complete": min(complete, default=None),
        "last_complete": max(complete, default=None), "empirical_use_authorized": False,
        "scope": "12E inventory only. No label prices, outcome analysis or independent authorization."})


def verify(record):
    return reproduce(record, build(check(record, "history-audit")))

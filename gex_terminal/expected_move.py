"""Offline SPX volatility proxy. Its calendar is independent of option pricing."""

from datetime import date, timedelta
import math
import re
from zoneinfo import ZoneInfo

from .offline_receipts import check, number, reproduce, require, seal, stamp

EASTERN = ZoneInfo("America/New_York")
LEVELS = {"lower_wall": -1, "lower_shelf": -.5, "anchor": 0, "upper_shelf": .5, "upper_wall": 1}
FRESH = timedelta(minutes=5)


def example():
    return {
        "projection": projection_input("ESU26", "2026-08-21T20:00:00Z", 6025, 6000),
        "source": "Synthetic SPX and volatility example", "origin": "synthetic",
        "calendar": "Synthetic US cash week, full sessions", "short_sessions": [],
        "sessions": [f"2026-08-{d}" for d in range(24, 29)],
        "prior_close": "2026-08-21T20:00:00Z", "cutoff": "2026-08-21T20:00:00Z",
        "anchor": 6000, "anchor_at": "2026-08-21T20:00:00Z",
        "vol_percent": 15.8745078664, "vol_at": "2026-08-21T20:00:00Z",
    }


def schedule(data):
    require(data["origin"] in ("synthetic", "manual", "authorized-history")
            and all(isinstance(data[k], str) and data[k].strip() for k in ("calendar", "source")),
            "Identify the offline source and exchange calendar.")
    days = [date.fromisoformat(d) for d in data["sessions"]]
    require(1 <= len(days) <= 5 and days == sorted(set(days))
            and all(d.weekday() < 5 and d.isocalendar()[:2] == days[0].isocalendar()[:2] for d in days)
            and set(data["short_sessions"]) <= set(data["sessions"]),
            "Declare scheduled trading dates in order within one week.")
    prior = stamp(data["prior_close"]).astimezone(EASTERN)
    require(1 <= (days[0] - prior.date()).days <= 4 and prior.weekday() < 5
            and prior.strftime("%H:%M:%S") in ("16:00:00", "13:00:00"),
            "Declare the preceding scheduled cash close.")
    return days


def native(data, *, opening=False):
    days = schedule(data)
    cutoff = stamp(data["cutoff"])
    ref = stamp(data["prior_close"])
    if opening:
        ref = cutoff.astimezone(EASTERN).replace(hour=9, minute=30, second=0, microsecond=0)
        require(ref.date() == days[0], "Use the first scheduled cash open.")
    result = {"formula": "SPX-sqrt-252.v1", "unit": "SPX points",
              "short_session_weight": 1, "status": "available", "maps": {}}
    for key, when in (("anchor", "anchor_at"), ("vol_percent", "vol_at")):
        if not number(data.get(key), low=1e-8) or not data.get(when):
            return {**result, "status": "missing " + key}
        t = stamp(data[when])
        if t > cutoff or ref > cutoff:
            return {**result, "status": "future " + key}
        if not 0 <= (ref - t).total_seconds() <= (0 if key == "anchor" else FRESH.total_seconds()):
            return {**result, "status": "stale " + key}
    if cutoff - ref > FRESH:
        return {**result, "status": "stale cutoff"}
    for horizon, n in (("daily", 1), ("weekly", len(days))):
        move = data["anchor"] * (data["vol_percent"] / 100) * math.sqrt(n / 252)
        levels = {key: data["anchor"] + k * move for key, k in LEVELS.items()}
        result["maps"][horizon] = {"n": n, "em": move, "spx": levels}
    return result


def build(data):
    opening = "original" in data
    if opening:
        parent = data["original"]
        require(isinstance(parent, dict) and isinstance(parent.get("inputs"), dict)
                and "original" not in parent["inputs"], "Reference a single original map.")
        old = verify(parent)["inputs"]
        prior_projection = old.get("projection") or {}
        require(parent["result"]["status"] == "available"
                and all(stamp(prior_projection[k]) <= stamp(data["cutoff"])
                        for k in ("as_of", "es_at", "spx_at") if prior_projection.get(k)),
                "An opening scenario requires an original known by the new cutoff.")
        require(isinstance(data.get("reason"), str) and data["reason"].strip()
                and all(data[k] == old[k] for k in ("sessions", "prior_close", "calendar", "short_sessions", "origin"))
                and stamp(data["cutoff"]) > stamp(old["cutoff"]),
                "Supply a reason and keep the original horizon.")
    result = native(data, opening=opening)
    result["scenario"] = "cash-open" if opening else "original"
    result["projection_status"] = projection(data, result)
    return seal("expected-move", data, result)


def verify(record):
    return reproduce(record, build(check(record, "expected-move")))


def projection_input(contract, instant, es, spx):
    return {"contract": contract, "es_contract": contract, "as_of": instant,
            "active_on": stamp(instant).astimezone(EASTERN).date().isoformat(),
            "es": es, "es_at": instant, "spx": spx, "spx_at": instant}


def projection(data, result):
    p = data.get("projection") or {}
    if not isinstance(p, dict):
        return "missing projection"
    if not result["maps"]:
        return result["status"]
    if not all(number(p.get(k), low=.01) for k in ("spx", "es")) or not all(
            p.get(k) for k in ("as_of", "spx_at", "es_at", "contract", "es_contract")):
        return "missing synchronized prices or contract"
    if not re.fullmatch(r"ES[HMUZ](?:[0-9]{1,2}|[0-9]{4})", p["contract"]) or p["contract"] != p["es_contract"]:
        return "different or unidentified ES contract"
    as_of, es_at, cash_at = (stamp(p[k]) for k in ("as_of", "es_at", "spx_at"))
    local = as_of.astimezone(EASTERN)
    day = local.date().isoformat()
    suffix = p["contract"][3:]
    month = 3 * ("HMUZ".index(p["contract"][2]) + 1)
    scale = 10 ** len(suffix)
    year = local.year // scale * scale + int(suffix)
    if len(suffix) < 4 and year < local.year - scale // 2:
        year += scale
    if (year, month) < (local.year, local.month) or (len(suffix) == 1 and year >= local.year + 5):
        return "expired or ambiguous ES delivery"
    if p.get("active_on") != day:
        return "missing active contract declaration for this date"
    if "original" in data and as_of != stamp(data["cutoff"]):
        return "opening basis must be frozen at the scenario cutoff"
    close = 1300 if day in data["short_sessions"] else 1600
    if as_of < stamp(data["cutoff"]) or max(es_at, cash_at) > as_of:
        return "future observation"
    if as_of - min(es_at, cash_at) > FRESH or abs(es_at - cash_at) > timedelta(seconds=1):
        return "stale or unsynchronized prices"
    for t in (as_of, cash_at, es_at):
        et = t.astimezone(EASTERN)
        if t != stamp(data["prior_close"]) and (
            day not in data["sessions"] or et.date() != local.date() or
            not 93000 <= int(et.strftime("%H%M%S")) <= close * 100):
            return "outside declared cash session"
    if cash_at == stamp(data["anchor_at"]) and p["spx"] != data["anchor"]:
        return "conflicting cash prints"
    basis = p["es"] - p["spx"]
    result.update(basis=basis, contract=p["contract"], as_of=p["as_of"], projection_unit="ES points")
    for horizon, row in result["maps"].items():
        if horizon == "daily" and local.date() > date.fromisoformat(data["sessions"][0]):
            row["unavailable"] = "basis after daily session"
            continue
        row["es"] = {key: level + basis for key, level in row["spx"].items()}
    return "available"

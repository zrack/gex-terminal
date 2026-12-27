"""Offline SPX volatility proxy. Its calendar is independent of option pricing."""

from datetime import date, timedelta
import math
from zoneinfo import ZoneInfo

from .offline_receipts import check, number, reproduce, require, seal, stamp

EASTERN = ZoneInfo("America/New_York")
LEVELS = {"lower_wall": -1, "lower_shelf": -.5, "anchor": 0, "upper_shelf": .5, "upper_wall": 1}
FRESH = timedelta(minutes=5)


def example():
    return {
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
    return seal("expected-move", data, native(data))


def verify(record):
    return reproduce(record, build(check(record, "expected-move")))

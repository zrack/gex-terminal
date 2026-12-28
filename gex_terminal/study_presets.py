"""ES-only saved price prefixes for new offline studies."""

from datetime import date, datetime, time, timedelta
import re

from .offline_receipts import check, number, reproduce, require, seal, stamp
from .price_levels import PACIFIC, calculate_levels

PRESETS = {"opening": time(7), "ema": time(7, 50)}
SCHEDULE = "Pacific weekday regular session from 06:30, right edge excluded"


def example(day="2026-08-24", preset="opening"):
    start = datetime.combine(date.fromisoformat(day), time(6, 30), PACIFIC)
    def tick(t, price):
        return {"time": t.isoformat(), "price": price, "contract": "ESU26"}

    return {"preset": preset, "day": day, "contract": "ESU26", "origin": "synthetic",
            "source": "Synthetic five-minute observations", "personal": tick(start, 6003),
            "prices": [tick(start + timedelta(minutes=i), 6000 + (i % 4 - 1) * .25)
                       for i in range(0, 81 if preset == "ema" else 31, 5)]}


def build(data):
    require(set(data) == {"preset", "day", "contract", "origin", "source", "personal", "prices"}
            and data["origin"] in ("synthetic", "authorized-history") and data["source"]
            and re.fullmatch(r"ES[HMUZ][0-9]{1,4}", data["contract"]), "Identify one offline ES source.")
    day = date.fromisoformat(data["day"])
    require(day.weekday() < 5, "Use a scheduled weekday.")
    cutoff = datetime.combine(day, PRESETS[data["preset"]], PACIFIC)
    ticks = []
    for item in data["prices"]:
        t = stamp(item["time"])
        require(set(item) == {"contract", "price", "time"} and t <= cutoff and
                item["contract"] == data["contract"] and number(item["price"], low=.25),
                "Use only same-contract prices available at cutoff.")
        ticks.append((t, item["price"], None))
    refs = calculate_levels(ticks, cutoff, "ES")
    levels = {x["id"]: x["price"] for x in refs["levels"]}
    required = ("or30_high", "or30_low", "prior_high", "prior_low", "pivot", "r1", "s1")
    if data["preset"] == "ema":
        required = ("ema8",)
    personal = data["personal"]
    if personal is not None:
        require(isinstance(personal, dict) and set(personal) == {"time", "price", "contract"}
                and stamp(personal["time"]) <= cutoff and personal["contract"] == data["contract"]
                and number(personal["price"], low=.25) and personal["price"] % .25 == 0,
                "Use a same-contract personal marker available at cutoff on the ES tick grid.")
        levels["personal"] = personal["price"]
    spot = ticks[-1][1] if ticks and cutoff - ticks[-1][0] <= timedelta(minutes=5) else None
    return seal("es-preset", data, {
        "completed_10m_bars": 8 if data["preset"] == "ema" and "ema8" in levels else None,
        "schedule": SCHEDULE, "cutoff": cutoff.isoformat(), "spot": spot,
        "references": {k: levels.get(k) for k in (*required, "personal")},
        "eligible": spot is not None and all(k in levels for k in required[:2]),
        "unavailable": refs["unavailable"],
    })


def verify(record):
    return reproduce(record, build(check(record, "es-preset")))

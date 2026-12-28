"""First observed touch and subsequent signed path, independent of visit scores."""

from datetime import timedelta

from .offline_receipts import check, number, reproduce, require, seal, stamp


def path(points, contract, start, stop, *, include_start=False):
    """Require ordered observations, bounded gaps, and an observed endpoint."""
    previous, prices = start, []
    if not isinstance(points, list) or not points:
        return [], "missing path"
    for row in points:
        if not isinstance(row, dict) or row.get("contract") != contract:
            return [], "contract change"
        if not number(row.get("price"), low=.01) or not row.get("time"):
            return [], "missing price or time"
        try:
            t = stamp(row["time"])
        except (ValueError, OverflowError):
            return [], "invalid observation time"
        if not (include_start and not prices and t == start) and not previous < t <= stop:
            return [], "outside window or unordered"
        if t - previous > timedelta(minutes=5):
            return [], "coverage gap"
        previous = t
        prices.append((t, row["price"]))
    return (prices, None) if previous == stop else ([], "missing endpoint")


def rules():
    return {"horizon_minutes": 10, "rejection": 2, "continuation": 2, "first_touch": "within one tick"}


def validate(rule, *, crossing=False):
    require(set(rule) == set(rules()) and rule["first_touch"] == ("at or beyond" if crossing else "within one tick")
            and type(rule["horizon_minutes"]) is int and 1 <= rule["horizon_minutes"] <= 30
            and all(number(rule[k], low=.25) for k in ("rejection", "continuation")),
            "Specify first touch, positive thresholds and a fixed horizon.")


def measure(prices, level, direction, rule, *, crossing=False):
    """Positive means movement in the declared continuation direction."""
    validate(rule, crossing=crossing)
    require(type(direction) is int and direction in (-1, 1), "Declare the approach sign.")
    for index, (t, price) in enumerate(prices):
        if (direction * (price-level) >= 0 if crossing else abs(price-level) <= .25):
            break
    else:
        return {"status": "no touch"}
    stop = t + timedelta(minutes=rule["horizon_minutes"])
    moves = []
    status = "unresolved"
    for at, observed in prices[index:]:
        if at > stop:
            break
        move = direction * (observed - price)
        moves.append(move)
        if status == "unresolved":
            if move >= rule["continuation"]:
                status = "continuation"
            elif move <= -rule["rejection"]:
                status = "rejection"
        if at == stop:
            return {"status": status, "first_touch": t.isoformat(), "direction": direction,
                    "favorable": max(moves), "adverse": -min(moves), "fixed_move": move}
    return {"status": "unknown horizon", "first_touch": t.isoformat()}


def register(data):
    validate(data["rule"])
    require(set(data) == {"rule", "contract", "cutoff", "level", "direction", "reference"}
            and data["reference"] and data["contract"] and number(data["level"], low=.25)
            and type(data["direction"]) is int and data["direction"] in (-1, 1), "Identify the reviewed Watch and its approach.")
    stamp(data["cutoff"])
    return seal("reaction-plan", data, {"window_minutes": 30})


def observations(start, contract, values, interval=5):
    return [{"price": p, "time": (start + timedelta(minutes=i*interval)).isoformat(), "contract": contract}
            for i, p in enumerate(values, 1)]


def example():
    d = {"reference": "Synthetic opening Watch", "contract": "ESU26", "cutoff": "2026-08-24T14:00:00Z",
         "level": 6000, "direction": 1, "rule": rules()}
    return {"plan": register(d), "prices": observations(stamp(d["cutoff"]), d["contract"],
                                                       [5999, 6000, 5997, 6001, 6002, 6003])}


def build(data):
    plan = check(data["plan"], "reaction-plan")
    reproduce(data["plan"], register(plan))
    start = stamp(plan["cutoff"])
    prices, reason = path(data["prices"], plan["contract"], start, start + timedelta(minutes=30))
    outcome = {"status": reason} if reason else measure(prices, plan["level"], plan["direction"], plan["rule"])
    return seal("reaction", data, outcome)


def verify(record):
    return reproduce(record, build(check(record, "reaction")))

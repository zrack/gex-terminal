"""Compare three standalone positioning models on one frozen checkpoint."""

from collections import Counter

from .contracts import parse_market_datetime
from . import wind_tunnel as wind
from .offline_receipts import check, reproduce, require, seal

MODELS = ("open_interest", "raw_trade_volume", "directionalized_trade_volume")


def example():
    return {"session": "wind-tunnel-lab", "checkpoint": 33}


def input_context(checkpoint):
    rows, src = checkpoint.rows, checkpoint.source
    simulated = [str(r.get("provider")).casefold() == "synthetic" for r in rows]
    synthetic = bool(src["synthetic"] or any(simulated) or src.get("quality", {}).get("health") == "simulated")
    ages = [parse_market_datetime(r.get("event_time")) for r in rows]
    return {
        "origin": "mixed" if any(simulated) and not all(simulated) else "synthetic" if synthetic else "observed",
        "oi_reference_dates": sorted({r["open_interest_reference_date"] for r in rows
                                      if r.get("open_interest_reference_date")}),
        "oi_undated": sum(r.get("position_source") == "open_interest" and
                          not r.get("open_interest_reference_date") for r in rows),
        "oldest_event_seconds": max(((checkpoint.as_of - t).total_seconds() for t in ages if t), default=None),
        "undated_events": ages.count(None),
    }


def universe(rows):
    # Only positioning weights may differ. Preserve contract multiplicity.
    keys = ("provider", "contract_id", "strike", "option_type", "expiry_timestamp", "expiry",
            "remaining_dte", "pricing_model", "exercise_style", "multiplier", "base_iv")
    return Counter(tuple(row[k] for k in keys) for row in rows)


def column(state):
    summary = state["summary"] or {}
    matrix = state["matrix"] or {}
    fresh = state["iv_freshness"]
    return {
        "model": state["model"], "status": state["status"], "reason": state["reason"],
        "net_usd_per_percent": summary.get("total_net_gex"), "sign": summary.get("net_sign"),
        "gamma_wall": summary.get("gamma_wall"), "call_wall": matrix.get("call_wall_strike"),
        "put_wall": matrix.get("put_wall_strike"), "flip": summary.get("strike_profile_flip"),
        "selected": state["counts"]["selected_rows"], "contributors": len(state["contracts"]),
        "priced": fresh["priced_contract_count"],
        "unpriced": fresh["unpriced_contract_count"],
        "known_iv_ages": fresh["known_age_contract_count"],
        "unknown_iv_ages": fresh["unknown_contract_count"],
        "iv_age_seconds": state["iv_freshness"]["max_age_seconds"],
        "directional_coverage": state.get("directional_coverage"),
    }


def support(models, key):
    groups = {}
    for c in models:
        if c["status"] == "available" and c[key] is not None:
            groups.setdefault(str(c[key]), []).append(c["model"])
    count = sum(map(len, groups.values()))
    return {"available": count, "groups": groups, "unanimous": count == 3 and len(groups) == 1}


async def build(data):
    request = wind.normalize_request(data)
    require(not any(request[k] for k in ("spot_shift", "iv_shift", "time_advance", "exclude_nearest_expiry")),
            "Compare original checkpoint assumptions only.")
    checkpoint = await wind._checkpoint(request)
    result = {"source": checkpoint.source, "spot": checkpoint.spot,
              "inputs_at_cutoff": input_context(checkpoint),
              "engine": wind.calculation_identity(), "models": []}
    cache = wind._GammaCache()
    nearest, populations = [], []
    for model in MODELS:
        state = wind._state(checkpoint, {**request, "model": model}, gamma_cache=cache)
        c = column(state)
        result["models"].append(c)
        rows = state["contracts"]
        if state["status"] == "available":
            populations.append(universe(rows))
        if (state["status"] != "available" or not rows or c["selected"] != c["priced"]
                or any(row["expiry_authority"] != "exact_timestamp" for row in rows)):
            continue
        nearest.append(min(rows, key=lambda r: r["remaining_dte"])["expiry_timestamp"])
    mismatch = any(values != populations[0] for values in populations)
    result["population_mismatch"] = mismatch
    if mismatch:
        result["unavailable"] = "Different contributing contracts or pricing inputs. Compare standalone columns only."
    elif len(nearest) == 3 and len(set(nearest)) == 1:
        result["removed_expiry"] = nearest[0]
        for c in result["models"]:
            branch = {**request, "exclude_nearest_expiry": True, "model": c["model"]}
            c["without_nearest"] = column(wind._state(checkpoint, branch, gamma_cache=cache))
    else:
        result["unavailable"] = "Require complete pricing and a shared exact nearest expiry across three models."
    for field, key in (("walls", "gamma_wall"), ("signs", "sign")):
        result[field] = support([] if mismatch else result["models"], key)
    return seal("agreement", request, result)


async def verify(record):
    return reproduce(record, await build(check(record, "agreement")))

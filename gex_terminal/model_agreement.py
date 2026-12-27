"""Compare three standalone positioning models on one frozen checkpoint."""

from . import wind_tunnel as wind
from .offline_receipts import check, reproduce, require, seal

MODELS = ("open_interest", "raw_trade_volume", "directionalized_trade_volume")


def example():
    return {"session": "wind-tunnel-lab", "checkpoint": 33}


def column(state):
    summary = state["summary"] or {}
    matrix = state["matrix"] or {}
    coverage = state.get("pricing_coverage") or {}
    return {
        "model": state["model"], "status": state["status"], "reason": state["reason"],
        "net_usd_per_percent": summary.get("total_net_gex"), "sign": summary.get("net_sign"),
        "gamma_wall": summary.get("gamma_wall"), "call_wall": matrix.get("call_wall_strike"),
        "put_wall": matrix.get("put_wall_strike"), "flip": summary.get("strike_profile_flip"),
        "selected": state["counts"]["selected_rows"], "priced": len(state["contracts"]),
        "unpriced": coverage.get("unpriced_contract_count", state["counts"].get("unpriced_rows", 0)),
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
              "engine": wind.calculation_identity(), "models": []}
    cache = wind._GammaCache()
    nearest = []
    for model in MODELS:
        state = wind._state(checkpoint, {**request, "model": model}, gamma_cache=cache)
        c = column(state)
        result["models"].append(c)
        rows = state["contracts"]
        if (state["status"] != "available" or not rows or c["selected"] != c["priced"]
                or any(row["expiry_authority"] != "exact_timestamp" for row in rows)):
            continue
        nearest.append(min(rows, key=lambda r: r["remaining_dte"])["expiry_timestamp"])
    if len(nearest) == 3 and len(set(nearest)) == 1:
        result["removed_expiry"] = nearest[0]
        for c in result["models"]:
            branch = {**request, "exclude_nearest_expiry": True, "model": c["model"]}
            c["without_nearest"] = column(wind._state(checkpoint, branch, gamma_cache=cache))
    else:
        result["unavailable"] = "Require complete pricing and a shared exact nearest expiry across three models."
    result["walls"] = support(result["models"], "gamma_wall")
    result["signs"] = support(result["models"], "sign")
    return seal("agreement", request, result)


async def verify(record):
    return reproduce(record, await build(check(record, "agreement")))

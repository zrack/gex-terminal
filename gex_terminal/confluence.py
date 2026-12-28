"""Geometric proximity only. Every level retains its own provenance."""

from . import expected_move as em, model_agreement
from .offline_receipts import check, number, reproduce, require, seal, stamp


async def example():
    agreement = await model_agreement.build(model_agreement.example())
    close = "2026-09-03T20:00:00Z"
    cutoff = agreement["result"]["source"]["as_of"]
    # The bundled lab has no contract month. This fixture declares one for the exercise.
    data = {**em.example(), "sessions": ["2026-09-04"], "calendar": "Synthetic single-session week",
            "vol_percent": 252 ** .5, "prior_close": close, "cutoff": close, "anchor_at": close, "vol_at": close,
            "projection": em.projection_input("ESU26", cutoff, 6005, 5975)}
    return {"map": em.build(data), "agreement": agreement, "contract": "ESU26",
            "contract_checkpoint": agreement["result"]["source"]["checkpoint_sha256"],
            "horizon": "daily", "tolerance_ticks": 2,
            "observations": [{"family": "personal", "price": 6000.5, "source": "synthetic notebook",
                              "contract": "ESU26", "as_of": cutoff}]}


def clusters(rows, tolerance):
    """Maximal windows, bounded by total span. A bridge cannot extend a window."""
    ordered = sorted((v["price"], i) for i, v in enumerate(rows) if v["status"] == "aligned")
    groups = []
    last_end = 0
    for start, (price, _) in enumerate(ordered):
        end = max(last_end, start)
        while end < len(ordered) and ordered[end][0] - price <= tolerance:
            end += 1
        if end > last_end:
            ids = [idx for _, idx in ordered[start:end]]
            sources = sorted({rows[i]["lineage"] for i in ids})
            if len(sources) > 1:
                groups.append({"members": ids, "sources": sources, "span": ordered[end-1][0] - price})
        last_end = end
    return groups


async def build(data):
    tolerance = data["tolerance_ticks"]
    require(number(tolerance, high=400) and data["horizon"] in ("daily", "weekly"),
            "Choose daily or weekly and 0–400 ticks.")
    require(isinstance(data["observations"], list) and len(data["observations"]) <= 100,
            "Supply at most 100 price references.")
    agreement = (await model_agreement.verify(data["agreement"]))["result"]
    receipt = em.verify(data["map"])
    projection = receipt["result"]
    src, spot = agreement["source"], agreement["spot"]
    require(src["symbol"] == "ES", "Confluence requires an ES checkpoint.")
    cutoff = stamp(src["as_of"])
    reason = None
    if projection["projection_status"] != "available":
        reason = projection["projection_status"]
    elif (data["contract_checkpoint"] != src["checkpoint_sha256"]
          or projection["contract"] != data["contract"]):
        reason = "contract or checkpoint mismatch"
    elif (data["horizon"] == "daily" and cutoff.astimezone(em.EASTERN).date().isoformat()
          not in (receipt["inputs"]["sessions"][0], stamp(receipt["inputs"]["prior_close"]).astimezone(em.EASTERN).date().isoformat())):
        reason = "outside daily horizon"
    elif agreement["inputs_at_cutoff"]["origin"] != ("synthetic" if receipt["inputs"]["origin"] == "synthetic" else "observed"):
        reason = "incompatible source populations"
    elif stamp(projection["as_of"]) != cutoff or receipt["inputs"]["projection"]["es"] != spot:
        reason = "cutoff or underlying mismatch"
    elif agreement["population_mismatch"]:
        reason = agreement["unavailable"]
    elif src.get("session") == "wind-tunnel-lab" and data["contract"] != "ESU26":
        reason = "synthetic contract mismatch"
    levels = []
    horizon = projection["maps"].get(data["horizon"], {})
    bounds = horizon.get("es", {})

    def add(family, role, price, source, lineage, model, sign=None, status="aligned",
            *, contract, as_of):
        if reason and status == "aligned":
            status = reason
        distance = price - spot if status == "aligned" and price is not None else None
        levels.append({"family": family, "role": role, "price": price, "unit": "ES points",
                       "contract": contract, "as_of": as_of,
                       "source": source, "lineage": lineage, "model": model, "sign": sign,
                       "status": status, "points": distance, "ticks": distance * 4 if distance is not None else None,
                       "em_units": distance / horizon["em"] if distance is not None and not reason else None})

    for role in ("lower_wall", "lower_shelf", "upper_shelf", "upper_wall"):
        add("SPX volatility", role, bounds.get(role), receipt["sha256"], "SPX projection",
            projection["formula"], status=reason or "aligned",
            contract=projection.get("contract"), as_of=projection.get("as_of"))
    for c in agreement["models"]:
        issue = c["reason"]
        if not issue and (c["priced"] != c["selected"] or c["iv_age_seconds"] is None
                          or c["known_iv_ages"] != c["priced"] or c["unknown_iv_ages"] or c["iv_age_seconds"] > 300):
            issue = "stale or incomplete pricing"
        for role in ("gamma_wall", "call_wall", "put_wall", "flip"):
            add("native ES gamma", role, c[role], src["checkpoint_sha256"], "ES options",
                c["model"], c["sign"], issue or ("missing" if c[role] is None else "aligned"),
                contract="ESU26" if src["session"] == "wind-tunnel-lab" else data["contract"],
                as_of=src["as_of"])
    reserved = {receipt["sha256"], data["agreement"]["sha256"], src["checkpoint_sha256"],
                src["source_sha256"], "spx projection", "es options", "native es gamma", "spx volatility"}
    seen = set()
    for item in data["observations"]:
        family, source, price = item["family"], item["source"], item.get("price")
        require(family in ("opening-range", "personal") and isinstance(source, str) and source.strip(),
                "Supply a named price source.")
        identity = " ".join(source.casefold().split()).removeprefix("sha256:").strip()
        status = "aligned"
        if identity in reserved or not identity:
            status = "duplicate"
        elif not number(price, low=.01):
            price, status = None, "missing"
        elif item.get("contract") != data["contract"]:
            status = "contract mismatch"
        elif not item.get("as_of") or stamp(item["as_of"]) != cutoff:
            status = "stale or different cutoff"
        elif family == "opening-range" and (item.get("complete") is not True
                or cutoff.astimezone(em.EASTERN).hour < 10):
            status = "incomplete opening range"
        elif (identity, price) in seen:
            status = "duplicate"
        if status == "aligned":
            seen.add((identity, price))
        add(family, item.get("role", family), price, source, "price:" + identity, "observed",
            status=status, contract=item.get("contract"), as_of=item.get("as_of"))
    return seal("confluence", data, {
        "as_of": src["as_of"], "contract": data["contract"], "spot": spot, "levels": levels,
        "signs": agreement["signs"], "unavailable": reason,
        "to_upper_wall": None if reason else bounds["upper_wall"] - spot,
        "to_lower_wall": None if reason else spot - bounds["lower_wall"],
        "clusters": [] if reason else clusters(levels, tolerance / 4),
    })


async def verify(record):
    return reproduce(record, await build(check(record, "confluence")))

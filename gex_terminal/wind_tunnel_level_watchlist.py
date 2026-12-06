"""Choose one wall at a saved futures flip, then measure the choice against proximity."""

from datetime import datetime, timedelta, timezone
import hashlib
from importlib.resources import files

from . import wind_tunnel as wind
from . import wind_tunnel_decision_brief as brief
from .wind_tunnel_blind_replay import _timestamp, _underlying, select_flip
from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_saved_investigation import _request as flip_request


OPERATION = "level-watchlist"


def calculation_identity():
    identity = brief.calculation_identity()
    name = "wind_tunnel_level_watchlist.py"
    identity["implementation"][name] = hashlib.sha256(files("gex_terminal").joinpath(name).read_bytes()).hexdigest()
    return identity


def wall_roles(state):
    roles = {}
    if state["status"] == "available":
        for role, level in (("gamma", state["summary"]["gamma_wall"]),
                            ("call", state["matrix"]["call_wall_strike"]),
                            ("put", state["matrix"]["put_wall_strike"])):
            if level is not None:
                roles.setdefault(float(level), []).append(role)
    return roles


async def freeze(replay, sequence):
    if replay is None or replay.symbol not in brief.MARKETS:
        raise BlindReviewError("Open one saved ES or NQ capture for the Level Watchlist.")
    try:
        flip = await select_flip(replay, sequence)
        sequence = flip["request"]["sequence"]
        inputs = await replay.investigation(sequence, True)
    except (ValueError, OSError) as exc:
        raise BlindReviewError(f"Could not reproduce a priced net-GEX flip in this saved {replay.symbol} capture.") from exc
    cache = wind._GammaCache()
    after = wind._state(inputs["after"], inputs["model_request"], gamma_cache=cache)
    removed = wind._state(inputs["counterfactual"], inputs["model_request"], details=False, gamma_cache=cache)
    roles, remaining = wall_roles(after), wall_roles(removed)
    if not roles:
        raise BlindReviewError("The selected flip has no priced walls.")
    # Include standing exposure as well as changed contracts (even one that left the strike).
    exposure = {(r["provider"], r["contract_id"]): r for r in after["contracts"] if r["strike"] in roles}
    changes = {(r["provider"], r["contract_id"]): r for r in flip["contributions"] if r["strike"] in roles}
    drivers = {level: [] for level in roles}
    for key in exposure.keys() | changes.keys():
        row = exposure.get(key) or changes[key]
        change = changes.get(key)
        drivers[row["strike"]].append({
            "provider": key[0], "contract_id": key[1], "option_type": row["option_type"],
            "net_gex": exposure[key]["net_gex"] if key in exposure else None,
            "delta_gex": change["delta_gex"] if change else 0.0,
        })
    async with replay._lock:
        consumer = replay._consumer()
        async with consumer.offline_projection_batch():
            anchor, quote, _ = await brief._prefix(replay, consumer, sequence)
    spot = after["spot"]
    if wind._time(anchor[0]) != after["as_of"] or consumer.current_spot != spot:
        raise BlindReviewError(f"The {replay.symbol} quote did not reproduce at this flip.")
    provider, contract = _underlying(quote)
    candidates = []
    for level in sorted(roles, key=lambda price: (abs(price - spot), price)):
        candidates.append({"level": level, "distance_ticks": (level - spot) / brief.TICK,
                           "roles": roles[level],
                           "without_update_roles": remaining.get(level, []) if removed["status"] == "available" else None,
                           "drivers": sorted(drivers[level], key=lambda d: (-abs(d["delta_gex"]), -abs(d["net_gex"] or 0),
                                                                            d["provider"], d["contract_id"]))})
    return {"symbol": replay.symbol, "capture_sha256": replay.capture_sha256, "sequence": sequence,
            "cutoff": _timestamp(anchor), "spot": spot, "underlying_provider": provider,
            "underlying_contract_id": contract, "price_basis": brief._price_basis(quote),
            "test_rule": dict(brief.RULE), "model": flip["model"]["label"], "event": flip["event"],
            "removal_reason": removed["reason"], "candidates": candidates}


def candidate_price(case, level):
    if type(level) not in (float, int) or level not in [row["level"] for row in case["candidates"]]:
        raise BlindReviewError("Pick one of the frozen wall prices.")
    return float(level)


async def score(replay, case, first, final):
    # At most three distinct prices. Evaluate each on the full-resolution saved
    # stream using the decision brief's receipt-stable test and coverage rules.
    walls = []
    common = None
    scores = {}
    for candidate in case["candidates"]:
        level = candidate["level"]
        observed = await brief.observe_prices(replay, {**case, "level": level})
        wall = {key: observed.pop(key) for key in ("actual", "first_test", "reason")}
        walls.append({"level": level, **wall})
        if common is None:
            common = observed
        scores[level] = None if wall["actual"] is None else int(wall["actual"] == "tests")
    closest = case["candidates"][0]["level"]
    picked_score, closest_score = scores[final["level"]], scores[closest]
    delta = None if picked_score is None or closest_score is None else picked_score - closest_score
    outcome = {"walls": walls, "observation": common, "closest_level": closest, "closest_score": closest_score,
               "distance_score": scores[first["level"]], "watch_score": picked_score, "delta_vs_closest": delta}
    request = {"schema": wind.REQUEST_SCHEMA, "operation": OPERATION, "capture_sha256": case["capture_sha256"],
               "sequence": case["sequence"], "distance_pick": first, "watch_pick": final}
    identity = calculation_identity()
    result = {"schema": "gex-terminal.wind-tunnel.level-watchlist.v1", "version": wind.VERSION,
              "request": request, "request_sha256": wind._sha(request), "calculation": identity,
              "calculation_fingerprint": wind._sha(identity), "case": case, "outcome": outcome}
    result["result_sha256"] = wind._sha(result)
    return result


def validate_pick(case, pick):
    if not isinstance(pick, dict) or set(pick) != {"level", "locked_at"}:
        raise BlindReviewError("A receipt requires both locked picks.")
    candidate_price(case, pick["level"])
    try:
        stamp = datetime.fromisoformat(pick["locked_at"])
        if stamp.utcoffset() != timedelta(0):
            raise ValueError
    except (TypeError, ValueError) as exc:
        raise BlindReviewError("A locked pick requires a UTC timestamp.") from exc
    return stamp


async def reproduce(request, replay):
    if (set(request) != {"schema", "operation", "sequence", "capture_sha256", "distance_pick", "watch_pick"}
            or request["schema"] != wind.REQUEST_SCHEMA or request["operation"] != OPERATION
            or replay is None or replay.symbol not in brief.MARKETS):
        raise BlindReviewError("Reproduction requires a Level Watchlist receipt and its original saved ES or NQ capture.")
    try:
        flip_request({k: request[k] for k in ("sequence", "capture_sha256")}, replay.symbol)
        await replay.verify_capture(request["capture_sha256"])
    except (ValueError, OSError) as exc:
        raise BlindReviewError(f"Open the original saved {replay.symbol} capture for this receipt.") from exc
    case = await freeze(replay, request["sequence"])
    first, final = request["distance_pick"], request["watch_pick"]
    if validate_pick(case, final) < validate_pick(case, first):
        raise BlindReviewError("The final Watch must follow the distance pick.")
    return await score(replay, case, first, final)


class LevelWatchlist:
    def __init__(self, replay, sequence=None):
        self.replay, self.sequence = replay, sequence
        self.case = self.first = self.final = self.result = self.receipt_id = None

    async def status(self):
        if self.case is None:
            self.case = await freeze(self.replay, self.sequence)
        state = {key: self.case[key] for key in ("symbol", "capture_sha256", "sequence", "cutoff", "spot",
                                                 "underlying_contract_id", "price_basis")}
        state.update(stage="distance", candidates=[{k: row[k] for k in ("level", "distance_ticks")}
                                                  for row in self.case["candidates"]])
        if self.first is not None:
            state.update(stage="drivers", distance_pick=self.first, candidates=self.case["candidates"],
                         event=self.case["event"], model=self.case["model"], removal_reason=self.case["removal_reason"])
        if self.final is not None:
            state.update(stage="locked", watch_pick=self.final)
        if self.result is not None:
            state.update(stage="revealed", outcome=self.result["outcome"], test_rule=self.case["test_rule"],
                         receipt_sha256=self.receipt_id)
        return state

    async def pick(self, level, *, final=False):
        await self.status()
        price = candidate_price(self.case, level)
        if final and self.first is None:
            raise BlindReviewError("Lock the distance pick before reviewing drivers and choosing your Watch.")
        previous = self.final if final else self.first
        if previous is not None and previous["level"] != price:
            raise BlindReviewError("This pick is already locked.")
        if previous is None:
            pick = {"level": price, "locked_at": datetime.now(timezone.utc).isoformat()}
            if final:
                self.final = pick
            else:
                self.first = pick
        if final and self.result is None:
            self.result = await score(self.replay, self.case, self.first, self.final)
        return await self.status()

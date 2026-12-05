"""A point-in-time futures wall, a locked attention decision, and an observed price test."""

from datetime import datetime, timedelta, timezone
import hashlib
from importlib.resources import files

from . import wind_tunnel as wind
from . import wind_tunnel_blind_review as review
from .wind_tunnel_blind_replay import (
    HORIZON_MINUTES, _PricePath, _event_time, _seconds, _timestamp, _underlying, select_flip,
)
from .wind_tunnel_saved_investigation import _request as flip_request


OPERATION = "decision-brief"
MARKETS = ("ES", "NQ")
TICK = 0.25  # Both supported futures quote in quarter-index-point ticks.
MAX_GAP_SECONDS = 300
RULE = {"horizon_minutes": HORIZON_MINUTES, "tick_size": TICK, "tolerance_ticks": 1,
        "max_gap_seconds_for_no_test": MAX_GAP_SECONDS, "method": "observed_price_in_band"}


def calculation_identity():
    identity = review.calculation_identity()
    name = "wind_tunnel_decision_brief.py"
    identity["implementation"][name] = hashlib.sha256(files("gex_terminal").joinpath(name).read_bytes()).hexdigest()
    return identity


def choices(attention, forecast):
    if attention not in ("watch", "pass") or forecast not in ("tests", "no_test"):
        raise review.BlindReviewError("Choose Watch or Pass and make a separate 30-minute price call.")
    return {"attention": attention, "forecast": forecast}


def _price_basis(message):
    return {"databento_bbo_1s_midpoint": "1-second best-bid/offer midpoint",
            "databento_mbp1_midpoint": "best-bid/offer midpoint"}.get(message.get("price_source"), "recorded futures price")


async def _prefix(replay, consumer, sequence):
    """Recover the accepted quote and nanosecond market clock through the flip."""
    offset = replay._first_offset
    anchor = quote = None
    for _ in range(sequence + 1):
        event, offset = replay._event(offset)
        if not await replay._apply(consumer, event):
            continue
        message = event["message"]
        key = _event_time(message)
        anchor = max(anchor, key) if anchor else key
        if message["type"] == "underlying_tick":
            quote = message
    if anchor is None or quote is None:
        raise review.BlindReviewError("The capture could not reproduce the brief cutoff.")
    return anchor, quote, offset


async def read_brief(replay, sequence):
    if replay is None or replay.symbol not in MARKETS:
        raise review.BlindReviewError("Open one saved ES or NQ capture for this decision brief.")
    try:
        flip = await select_flip(replay, sequence)
        sequence = flip["request"]["sequence"]
        inputs = await replay.investigation(sequence, False)
    except (ValueError, OSError) as exc:
        raise review.BlindReviewError(f"Could not open a priced net-GEX flip in the selected {replay.symbol} capture.") from exc
    observed = flip["after"]
    level = observed["summary"]["gamma_wall"]
    if level is None:
        raise review.BlindReviewError("This flip has no priced gamma wall to test.")
    alternatives = {}
    cache = wind._GammaCache()
    for model in ("raw_trade_volume", "open_interest"):
        state = wind._state(inputs["after"], {**inputs["model_request"], "model": model},
                            details=False, gamma_cache=cache)
        alternatives[model] = {"status": state["status"], "reason": state["reason"], "summary": state["summary"]}
    async with replay._lock:
        consumer = replay._consumer()
        async with consumer.offline_projection_batch():
            anchor, quote, _ = await _prefix(replay, consumer, sequence)
    if wind._time(anchor[0]) != observed["as_of"] or consumer.current_spot != observed["spot"]:
        raise review.BlindReviewError("The saved price does not match the selected flip cutoff.")
    provider, contract_id = _underlying(quote)
    removal = flip["counterfactual"]
    return {"symbol": replay.symbol, "capture_sha256": flip["request"]["capture_sha256"], "sequence": sequence,
            "cutoff": _timestamp(anchor), "spot": observed["spot"], "level": level,
            "price_basis": _price_basis(quote), "underlying_provider": provider, "underlying_contract_id": contract_id,
            "distance_ticks": (level - observed["spot"]) / TICK, "test_rule": dict(RULE),
            "model": flip["model"]["label"], "sign_before": flip["before"]["summary"]["net_sign"],
            "sign_after": observed["summary"]["net_sign"], "event": flip["event"],
            "driver": next(iter(flip["contributions"]), None),
            "without_update": removal["summary"] if removal else None,
            "removal_reason": flip["counterfactual_reason"], "models": alternatives}


async def observe_prices(replay, brief):
    """Test every accepted same-contract price before sampling the display path."""
    sequence, level = brief["sequence"], brief["level"]
    async with replay._lock:
        await replay._prepare()
        consumer = replay._consumer()
        async with consumer.offline_projection_batch():
            anchor, quote, offset = await _prefix(replay, consumer, sequence)
            identity = _underlying(quote)
            if _timestamp(anchor) != brief["cutoff"]:
                raise review.BlindReviewError("The capture could not reproduce the brief cutoff.")
            target = (anchor[0] + timedelta(minutes=HORIZON_MINUTES), anchor[1])
            path = _PricePath(anchor, sequence, consumer.current_spot)
            reached = switched = False
            price_bases = set()
            excluded = 0
            first_test = low = high = None
            for _ in range(sequence + 1, replay._metadata["event_count"]):
                event, offset = replay._event(offset)
                message = event["message"]
                key = _event_time(message)
                if key >= target:
                    reached = True
                if key > target:
                    break
                if message["type"] == "underlying_tick" and key < path.last_time:
                    excluded += 1
                    continue
                if not await replay._apply(consumer, event) or message["type"] != "underlying_tick":
                    continue
                if _underlying(message) != identity:
                    switched = True
                    break
                if key == anchor:
                    excluded += 1
                    continue
                price = consumer.current_spot
                price_bases.add(_price_basis(message))
                path.add(key, event["sequence"], price)
                low = price if low is None else min(low, price)
                high = price if high is None else max(high, price)
                if first_test is None and abs(price - level) <= TICK:
                    first_test = {"as_of": _timestamp(key), "sequence": event["sequence"], "price": price}

    max_gap = max(path.max_gap, _seconds(path.last_time, target))
    actual, reason = None, None
    if identity[1] is None:
        reason = "The capture does not identify the underlying futures contract."
    elif switched:
        reason = "The underlying futures contract changed during the observation window."
    elif first_test:
        actual = "tests"
    elif not reached:
        reason = "The capture ends before the 30-minute horizon."
    elif not path.observed:
        reason = f"No matching {replay.symbol} prices were observed after the cutoff."
    elif max_gap > MAX_GAP_SECONDS:
        reason = f"Matching {replay.symbol} prices are more than five minutes apart across the window."
    else:
        actual = "no_test"
    points, sampling = path.output()
    return {"actual": actual, "reason": reason, "first_test": first_test, "target": _timestamp(target),
            "low": low, "high": high, "price_bases": sorted(price_bases), "price_path": points, "sampling": sampling,
            "observations": path.observed, "largest_gap_seconds": max_gap, "capture_reaches_target": reached,
            "excluded_prices": excluded, "underlying_provider": identity[0], "underlying_contract_id": identity[1]}


async def _result(replay, brief, commit):
    outcome = await observe_prices(replay, brief)
    actual = outcome["actual"]
    outcome["correct"] = commit["forecast"] == actual if actual is not None else None
    request = {"schema": wind.REQUEST_SCHEMA, "operation": OPERATION, "sequence": brief["sequence"],
               "capture_sha256": brief["capture_sha256"], **commit}
    identity = calculation_identity()
    result = {"schema": "gex-terminal.wind-tunnel.decision-brief.v1", "version": wind.VERSION,
              "request": request, "request_sha256": wind._sha(request), "calculation": identity,
              "calculation_fingerprint": wind._sha(identity), "brief": brief, "commit": commit, "outcome": outcome}
    result["result_sha256"] = wind._sha(result)
    return result


async def decision_brief(request, replay):
    if replay is None or replay.symbol not in MARKETS:
        raise review.BlindReviewError("Reproduction requires the original saved ES or NQ capture.")
    if (set(request) != {"schema", "operation", "sequence", "capture_sha256", "attention", "forecast", "committed_at"}
            or request["schema"] != wind.REQUEST_SCHEMA or request["operation"] != OPERATION):
        raise review.BlindReviewError(f"Invalid {replay.symbol} decision brief request.")
    commit = choices(request["attention"], request["forecast"])
    try:
        flip_request({key: request[key] for key in ("capture_sha256", "sequence")}, replay.symbol)
        stamp = datetime.fromisoformat(request["committed_at"])
        if stamp.utcoffset() != timedelta(0):
            raise ValueError
        commit["committed_at"] = stamp.isoformat()
        await replay.verify_capture(request["capture_sha256"])
    except (ValueError, TypeError, OSError) as exc:
        raise review.BlindReviewError(f"Could not verify the original saved {replay.symbol} capture and commitment.") from exc
    brief = await read_brief(replay, request["sequence"])
    return await _result(replay, brief, commit)


class DecisionBrief:
    def __init__(self, replay, sequence=None):
        self.replay = replay
        self.sequence = sequence
        self.brief = self.commit = self.result = self.receipt_id = None

    async def status(self):
        if self.brief is None:
            self.brief = await read_brief(self.replay, self.sequence)
        state = {"brief": self.brief, "commit": self.commit, "stage": "committed" if self.commit else "blind"}
        if self.result is not None:
            state.update(stage="revealed", outcome=self.result["outcome"], receipt_sha256=self.receipt_id)
        return state

    async def submit(self, attention, forecast):
        decision = choices(attention, forecast)
        await self.status()
        if self.commit is None:
            self.commit = {**decision, "committed_at": datetime.now(timezone.utc).isoformat()}
        elif any(self.commit[key] != value for key, value in decision.items()):
            raise review.BlindReviewError("The decision and forecast are already committed.")
        if self.result is None:
            self.result = await _result(self.replay, self.brief, self.commit)
        return await self.status()


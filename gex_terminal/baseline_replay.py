"""A saved price-only decision prefix independent of option events or modeled flips."""

from __future__ import annotations

from array import array
import asyncio
from datetime import datetime, time, timedelta, timezone
import math
import re
from zoneinfo import ZoneInfo

from . import wind_tunnel as wind
from .price_levels import calculate_levels
from .wind_tunnel_blind_replay import HORIZON_MINUTES, _event_time, _seconds, _timestamp, _underlying
from .wind_tunnel_decision_brief import MAX_GAP_SECONDS, TICK, _price_basis
from .wind_tunnel_level_watchlist import wall_roles
from .wind_tunnel_saved_replay import SavedReplay

PACIFIC = ZoneInfo("America/Los_Angeles")
MAX_CHART_POINTS = 480
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


async def _cutoff(replay, raw):
    if raw == "":
        offset = replay._first_offset
        for seq in range(replay._metadata["event_count"]):
            event, offset = replay._event(offset)
            if seq % 256 == 255:
                await asyncio.sleep(0)
            if event["message"]["type"] == "underlying_tick":
                local = _event_time(event["message"])[0].astimezone(PACIFIC)
                if time(6, 30) <= local.time() <= time(7):
                    return datetime.combine(local.date(), time(7), PACIFIC).astimezone(timezone.utc)
        raise ValueError("Select a Pacific cutoff. No underlying price from 06:30 to 07:00 Pacific was found.")
    if not isinstance(raw, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", raw):
        raise ValueError("Enter a Pacific minute in YYYY-MM-DDTHH:MM format.")
    try:
        local = datetime.fromisoformat(raw).replace(tzinfo=PACIFIC)
    except ValueError as exc:
        raise ValueError("Enter a valid Pacific date and time.") from exc
    if local.utcoffset() != local.replace(fold=1).utcoffset():
        raise ValueError("Choose an unambiguous Pacific minute outside a daylight saving transition.")
    return local.astimezone(timezone.utc)


def _trade_size(message):
    # Never silently treat a quote, option quantity, or cumulative volume as a futures trade.
    size = message.get("volume")
    if (message.get("price_source") == "futures_trade" and message.get("volume_semantics") == "incremental"
            and type(size) is int and 0 < size <= 2**53):
        return size
    return 0


def _prices(samples, cutoff, symbol):
    # Compact storage keeps a two-million-event input bounded. Display thinning
    # happens separately, never upstream of the indicator calculations.
    def tick(index):
        stamp, price, size = samples[index:index + 3]
        return EPOCH + timedelta(microseconds=int(stamp)), price, int(size) if size else None

    count = len(samples) // 3
    levels = calculate_levels((tick(i) for i in range(0, len(samples), 3)), cutoff, symbol)
    shown = min(count, MAX_CHART_POINTS)
    chart = []
    for index in range(shown):
        stamp, price, _ = tick(3 * (index * (count - 1) // max(1, shown - 1)))
        chart.append({"time": wind._time(stamp), "price": price})
    return chart, levels["levels"], [f"{key}: {why}" for key, why in levels["unavailable"].items()]


def _evidence(frozen, identity, cutoff, settings, multiplier):
    rows = tuple(sorted((r for r in frozen["rows"] if (r.get("provider"), r.get("underlying_contract_id")) == identity),
                        key=lambda row: (row["provider"], row["contract_id"], row["position_source"])))
    if not rows:
        return {"levels": [], "note": "No linked option contracts at the cutoff. The price comparison remains available."}
    cp = wind._Checkpoint({}, frozen["spot"], frozen["as_of"], rows, frozen["calculation_mode"], multiplier)
    advance = (cutoff - frozen["as_of"]).total_seconds() / 60
    state = wind._state(cp, {**settings, "time_advance": advance}, details=False)
    if state["status"] != "available":
        return {"levels": [], "note": state["reason"] or "No priced gamma evidence at the cutoff."}
    levels = [{"label": " / ".join(r.title() for r in roles) + " wall", "price": price}
              for price, roles in sorted(wall_roles(state).items())]
    crossing = state["summary"]["strike_profile_flip"]
    if crossing is not None:
        levels.append({"label": "Strike-profile crossing", "price": math.floor(crossing / TICK + .5) * TICK})
    note = ("Terminal selected proxy, linked contracts only. A strike-profile crossing is rounded to a tick. "
            "Coverage and IV age can limit the modeled levels.")
    return {"levels": levels, "note": note if levels else "No distinct modeled walls or crossing at the cutoff."}


class Prepared:
    def __init__(self, replay, chart, evidence, anchor, identity, offset, sequence):
        self.replay = replay
        self.chart = chart
        self.evidence = evidence
        self.anchor = anchor
        self.identity = identity
        self.offset = offset
        self.sequence = sequence

    def close(self):
        self.replay.close()

    async def evaluate(self, price):
        """Both choices use the same strict coverage gate, including observed visits."""
        if type(price) not in (float, int) or not math.isfinite(price) or price <= 0:
            raise ValueError("Choose a positive finite price.")
        replay = self.replay
        async with replay._lock:
            await replay._prepare()
            cutoff = (self.anchor, 0)
            target = (self.anchor + timedelta(minutes=HORIZON_MINUTES), 0)
            last_event = last_price = cutoff
            maximum_gap = 0
            first_test = reason = None
            reached = False
            observations = 0
            offset = self.offset
            consumer = replay._consumer()
            async with consumer.offline_projection_batch():
                for index in range(self.sequence, replay._metadata["event_count"]):
                    event, offset = replay._event(offset)
                    if index % 256 == 255:
                        await asyncio.sleep(0)
                    message = event["message"]
                    key = _event_time(message)
                    if key < last_event or key <= cutoff:
                        reason = "The observation window contains out-of-order events."
                        break
                    last_event = key
                    reached = key >= target
                    if key > target:
                        break
                    if message["type"] != "underlying_tick":
                        continue
                    if _underlying(message) != self.identity:
                        reason = "The underlying provider or futures contract changed."
                        break
                    if not await replay._apply(consumer, event):
                        continue
                    maximum_gap = max(maximum_gap, _seconds(last_price, key))
                    last_price = key
                    observations += 1
                    if first_test is None and abs(consumer.current_spot - price) <= TICK:
                        first_test = {"as_of": _timestamp(key), "price": consumer.current_spot, "sequence": index}
            maximum_gap = max(maximum_gap, _seconds(last_price, target))
            if reason is None:
                if not reached:
                    reason = "The capture ends before the 30-minute horizon."
                elif not observations or maximum_gap > MAX_GAP_SECONDS:
                    reason = "The 30-minute window lacks matching prices at least every five minutes."
            actual = None if reason else ("tests" if first_test else "no_test")
            return {"actual": actual, "reason": reason, "first_test": first_test if not reason else None,
                    "observations": observations, "target": _timestamp(target), "largest_gap_seconds": maximum_gap}


async def prepare(path, symbol, capture_id, cutoff):
    replay = SavedReplay(path, capture_id, symbol=symbol)
    try:
        await replay.verify_capture(capture_id)
        anchor = await _cutoff(replay, cutoff)
        header, offset = replay._event(0)
        synthetic = header["source"].get("synthetic") is True
        ticks = array("d")
        identity = last_event = last_price = None
        consumer = replay._consumer()
        sequence = 0
        async with consumer.offline_projection_batch():
            for _ in range(replay._metadata["event_count"]):
                event, after = replay._event(offset)
                message = event["message"]
                key = _event_time(message)
                if key > (anchor, 0):
                    break
                if last_event is not None and key < last_event:
                    raise ValueError("The saved prefix contains out-of-order market timestamps.")
                last_event = key
                offset = after
                sequence += 1
                if message["type"] == "underlying_tick":
                    current = _underlying(message)
                    if not current[1] or not message.get("provider") or identity and current != identity:
                        raise ValueError("The price prefix requires one identified provider and futures contract.")
                    identity = current
                if not await replay._apply(consumer, event) or message["type"] != "underlying_tick":
                    continue
                last_price = key
                basis = _price_basis(message)
                micros = (key[0] - EPOCH) // timedelta(microseconds=1)
                ticks.extend((micros, consumer.current_spot, _trade_size(message)))
                synthetic = synthetic or identity[0] == "synthetic"
        if last_price is None or _seconds(last_price, (anchor, 0)) > MAX_GAP_SECONDS:
            raise ValueError("Choose a cutoff with an identified futures price in the preceding five minutes.")
        prices, levels, unavailable = await asyncio.to_thread(_prices, ticks, anchor, symbol)
        chart = {"symbol": symbol, "cutoff": wind._time(anchor), "spot": consumer.current_spot,
                 "provider": identity[0], "contract": identity[1], "price_basis": basis,
                 "prices": prices, "levels": levels, "unavailable": unavailable, "synthetic": synthetic}
        try:
            frozen = await consumer.capture_wind_tunnel_state()
            evidence = await asyncio.to_thread(_evidence, frozen, identity, anchor, replay._settings, replay._multiplier)
        except (ValueError, ArithmeticError):
            evidence = {"levels": [], "note": "The captured option state cannot support a priced gamma comparison."}
        return Prepared(replay, chart, evidence, anchor, identity, offset, sequence)
    except BaseException:
        replay.close()
        raise

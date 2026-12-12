"""One-pass, price-only reference levels from an accepted single-contract prefix.

These are fixed weekday research windows, without exchange holiday or early
close adjustments. The caller owns contract, event ordering and trade provenance.
Missing prices are never interpolated and calendar gaps are never backfilled.
"""

from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from math import floor, isfinite
from zoneinfo import ZoneInfo


PACIFIC = ZoneInfo("America/Los_Angeles")
MAX_GAP = timedelta(minutes=5)
BAR = timedelta(minutes=10)
OPENING = (15, 30, 60)
PERIODS = (8, 9, 20, 21)
GRID = {"ES": 25, "NQ": 100}
SPARSE = "Missing observations or a gap over five minutes, including window edges."


@dataclass
class _Window:
    start: datetime
    last: datetime | None = None
    high: float = -float("inf")
    low: float = float("inf")
    close: float = 0.0
    gap: bool = False

    def observe(self, stamp, price):
        if stamp - (self.last or self.start) > MAX_GAP:
            self.gap = True
        self.last = stamp
        self.high = max(self.high, price)
        self.low = min(self.low, price)
        self.close = price

    def covered(self, end):
        return self.last is not None and not self.gap and end - self.last <= MAX_GAP


def _utc(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Price observations and cutoff require timezone-aware timestamps.")
    return value.astimezone(timezone.utc)


def calculate_levels(ticks, cutoff, symbol):
    """Stream ordered (aware timestamp, price, incremental trade size or None).

    Use only same-contract observations. Supply a size exclusively for an
    underlying futures trade, never quote size, cumulative or option volume.
    The completed ranges and bars exclude the right edge. Current spot and
    session VWAP can include a tick at the cutoff, before the regular close.
    """
    cutoff = _utc(cutoff)
    if symbol not in GRID:
        raise ValueError("Price levels require ES or NQ.")
    local = cutoff.astimezone(PACIFIC)
    day = local.date() + timedelta(days=int(local.hour >= 15))
    previous = day - timedelta(days=3 if day.weekday() == 0 else 1)

    def at(date, hour, minute=0):
        return datetime.combine(date, time(hour, minute), PACIFIC).astimezone(timezone.utc)

    start, end = at(day, 6, 30), at(day, 13)
    prior = _Window(at(previous, 6, 30))
    prior_end = at(previous, 13)
    night = _Window(at(day - timedelta(days=1), 15))
    regular, completed = _Window(start), _Window(start)
    ranges = [(n, start + timedelta(minutes=n), _Window(start)) for n in OPENING]
    elapsed = max(timedelta(), min(cutoff, end) - start)
    bar_count = elapsed // BAR
    bar_end = start + bar_count * BAR
    closes = [None] * bar_count
    weighted, volume, missing_size = 0.0, 0, False
    last, spot = None, None

    for stamp, price, size in ticks:
        stamp = _utc(stamp)
        if stamp > cutoff:
            break
        if last is not None and stamp < last:
            raise ValueError("Use time-ordered observations for price levels.")
        if type(price) not in (float, int) or not isfinite(price) or price <= 0:
            raise ValueError("Price observations must be positive and finite.")
        last, spot = stamp, float(price)
        if prior.start <= stamp < prior_end:
            prior.observe(stamp, spot)
        elif night.start <= stamp < start:
            night.observe(stamp, spot)
        elif start <= stamp < end:
            regular.observe(stamp, spot)
            if type(size) in (int, float) and 0 < size <= 2**53 and float(size).is_integer():
                volume += size
                weighted += spot * size
            else:
                missing_size = True
            offset = stamp - start
            for _, finish, window in ranges:
                if stamp < finish:
                    window.observe(stamp, spot)
            if stamp < bar_end:
                completed.observe(stamp, spot)
                closes[offset // BAR] = spot

    levels, unavailable = [], {}
    calendar = "Outside the fixed weekday schedule." if day.weekday() >= 5 else None

    def add(key, label, value):
        # Snap only the displayed, selectable level, never intermediate values.
        rounded = floor(value * 4 + 0.5) / 4
        if rounded > 0:
            levels.append({"id": key, "label": label, "price": rounded})
        else:
            unavailable[label] = "Calculated price is outside the positive tick grid."

    def pair(key, label, window, finish):
        if calendar:
            unavailable[label] = calendar
        elif cutoff < finish:
            unavailable[label] = "Window has not closed at this cutoff."
        elif not window.covered(finish):
            unavailable[label] = SPARSE
        else:
            add(key + "_high", label + " high", window.high)
            add(key + "_low", label + " low", window.low)
            return True
        return False

    for minutes, finish, window in ranges:
        pair(f"or{minutes}", f"Opening {minutes}m", window, finish)
    pair("overnight", "Overnight", night, start)
    if pair("prior", "Prior regular", prior, prior_end):
        pivot = (prior.high + prior.low + prior.close) / 3
        add("pivot", "Pivot P", pivot)
        add("r1", "Pivot R1", 2 * pivot - prior.low)
        add("s1", "Pivot S1", 2 * pivot - prior.high)
    else:
        unavailable["Pivots"] = unavailable["Prior regular"]

    if last is None or cutoff - last > MAX_GAP:
        unavailable["Round numbers"] = "No observed price within five minutes of cutoff."
    else:
        step = GRID[symbol]
        lower = floor(spot / step) * step
        add("round_floor", "Round floor", lower)
        add("round_next", "Next round", lower + step)

    for period in PERIODS:
        label = f"EMA {period} · 10m"
        if calendar:
            unavailable[label] = calendar
        elif bar_count < period:
            unavailable[label] = f"Requires {period} completed regular-session bars."
        elif not completed.covered(bar_end) or None in closes:
            unavailable[label] = SPARSE
        else:
            ema = sum(closes[:period]) / period
            for close in closes[period:]:
                ema += (close - ema) * 2 / (period + 1)
            add(f"ema{period}", label, ema)

    if calendar:
        unavailable["VWAP"] = calendar
    elif not regular.covered(min(end, cutoff)):
        unavailable["VWAP"] = SPARSE
    elif missing_size or not volume:
        unavailable["VWAP"] = "Requires incremental futures trade size on every regular observation."
    else:
        add("vwap", "VWAP", weighted / volume)

    return {"levels": levels, "unavailable": unavailable}

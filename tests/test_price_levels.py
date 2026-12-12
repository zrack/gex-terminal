"""Deterministic, price-only controls for the independent baseline."""

from datetime import datetime, timedelta, timezone
import unittest

from gex_terminal.price_levels import PACIFIC, calculate_levels


OPEN = datetime(2026, 3, 9, 6, 30, tzinfo=PACIFIC)  # Monday after the DST change.


def minutes(number):
    return timedelta(minutes=number)


def series(start, length, step=5):
    for offset in range(0, length, step):
        yield start + minutes(offset), 5000 + offset / 5, 1


def levels(ticks, cutoff, symbol="ES"):
    report = calculate_levels(iter(ticks), cutoff, symbol)
    result = {row["id"]: row["price"] for row in report["levels"]}
    assert len(result) == len(report["levels"])
    return result, report["unavailable"]


class PriceLevelTests(unittest.TestCase):
    def test_half_open_ranges_and_no_lookahead(self):
        observations = list(series(OPEN, 65))
        observations.append((OPEN + minutes(61), 9000, 100))
        first, missing = levels(observations, OPEN + minutes(15))
        self.assertEqual((first["or15_low"], first["or15_high"]), (5000, 5002))
        self.assertNotIn("or30_high", first)
        self.assertIn("not closed", missing["Opening 30m"])
        full, _ = levels(observations, OPEN + minutes(60))
        self.assertEqual(full["or30_high"], 5005)
        self.assertEqual(full["or60_high"], 5011)
        self.assertEqual(full["vwap"], 5006)
        self.assertEqual(full, levels(observations[:-1], OPEN + minutes(60))[0])

    def test_previous_weekday_and_overnight_follow_pacific_dst(self):
        friday = OPEN - timedelta(days=3)
        overnight = OPEN - minutes(930)
        ticks = [*series(friday, 390), (friday + minutes(390), 8000, 1),
                 *series(overnight, 930), (OPEN, 4000, 3)]
        utc = ((ts.astimezone(timezone.utc), price, size) for ts, price, size in ticks)
        values, _ = levels(utc, OPEN.astimezone(timezone.utc))
        self.assertEqual((values["prior_low"], values["prior_high"]), (5000, 5077))
        self.assertEqual((values["overnight_low"], values["overnight_high"]), (5000, 5185))
        self.assertEqual((values["pivot"], values["r1"], values["s1"]), (5051.25, 5102.75, 5025.75))
        self.assertEqual(values["vwap"], 4000)

    def test_ema_uses_completed_bar_closes_and_sma_seed(self):
        ticks = [(OPEN + minutes(i), 5000 + i // 10 if i % 10 == 5 else 8000, None)
                 for i in range(0, 215, 5)]
        early, missing = levels(ticks, OPEN + minutes(79))
        self.assertNotIn("ema8", early)
        self.assertIn("8 completed", missing["EMA 8 · 10m"])
        first, _ = levels(ticks, OPEN + minutes(80))
        self.assertEqual(first["ema8"], 5003.5)
        self.assertNotIn("ema9", first)
        final, _ = levels(ticks, OPEN + minutes(211))
        self.assertEqual([final[f"ema{p}"] for p in (8, 9, 20, 21)], [5016.5, 5016, 5010.5, 5010])

    def test_gaps_suppress_only_affected_windows(self):
        ticks = list(series(OPEN, 105))
        del ticks[5]  # gap between 20m and 30m, spanning the bar boundary
        values, missing = levels(ticks, OPEN + minutes(100))
        self.assertIn("or15_high", values)
        self.assertNotIn("or30_high", values)
        self.assertNotIn("ema8", values)
        self.assertNotIn("vwap", values)
        self.assertIn("gap", missing["Opening 60m"])
        self.assertIn("Pivots", missing)
        for partial in (ticks[2:], ticks[:2]):
            self.assertNotIn("or15_low", levels(partial, OPEN + minutes(15))[0])

    def test_no_vwap_from_quotes_or_missing_or_invalid_trade_sizes(self):
        for size in (None, 0, -1, True, 9.5):
            ticks = [(OPEN, 5000, 1), (OPEN + minutes(1), 5010, size)]
            values, missing = levels(ticks, OPEN + minutes(2))
            self.assertNotIn("vwap", values)
            self.assertIn("trade size", missing["VWAP"])
        ticks = [(OPEN, 5000, 1), (OPEN + minutes(1), 5010, 3.0)]
        self.assertEqual(levels(ticks, OPEN + minutes(2))[0]["vwap"], 5007.5)

    def test_instrument_grids_stale_spot_and_tick_rounding(self):
        ticks = [(OPEN, 5050.125, 1)]
        es, _ = levels(ticks, OPEN)
        nq, _ = levels(ticks, OPEN, "NQ")
        self.assertEqual((es["round_floor"], es["round_next"]), (5050, 5075))
        self.assertEqual((nq["round_floor"], nq["round_next"]), (5000, 5100))
        self.assertEqual(es["vwap"], 5050.25)
        self.assertNotIn("round_floor", levels(ticks, OPEN + minutes(6))[0])

    def test_weekend_holiday_and_early_close_are_not_reconstructed(self):
        saturday = OPEN - timedelta(days=2)
        values, missing = levels(series(saturday, 30), saturday + minutes(30))
        self.assertNotIn("or15_low", values)
        self.assertIn("weekday", missing["Opening 15m"])
        # A truncated Friday does not count as a full prior regular window.
        short = series(OPEN - timedelta(days=3), 210)
        self.assertNotIn("pivot", levels(short, OPEN)[0])
        self.assertFalse(levels([], OPEN)[0])

    def test_invalid_clock_price_and_market(self):
        with self.assertRaises(ValueError):
            levels([], OPEN, "SPX")
        with self.assertRaises(ValueError):
            levels([], OPEN.replace(tzinfo=None))
        for bad in (float("nan"), float("inf"), 0, -1, True):
            with self.assertRaises(ValueError):
                levels([(OPEN, bad, None)], OPEN)
        with self.assertRaises(ValueError):
            levels([(OPEN, 1, None), (OPEN - minutes(1), 1, None)], OPEN)

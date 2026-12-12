"""Independent cutoff, prefix isolation and strict same-contract post-cutoff visits."""

from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from gex_terminal import baseline_replay as baseline
from tests.test_wind_tunnel_decision_brief import events
from tests.test_wind_tunnel_saved_investigation import write_saved_flip_fixture


def fixture(symbol="ES", gamma=True):
    tick, _, call = events([], symbol=symbol)
    anchor = datetime.fromisoformat("2026-10-16T14:00:00Z")

    def at(minutes):
        return (anchor + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")

    # No flip. A call-only proxy is already positive whenever it becomes available.
    ticks = [{**tick, "event_time": at(i), "price": tick["price"] + i / 4} for i in range(-30, 31, 5)]
    if gamma:
        ticks.insert(4, {**call, "event_time": at(-11)})
    return ticks


class BaselineReplayTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    async def open(self, data, cutoff="", symbol="ES"):
        path, digest = await write_saved_flip_fixture(self.root, data, symbol=symbol)
        result = await baseline.prepare(path, symbol, digest, cutoff)
        self.addCleanup(result.close)
        return result

    async def test_no_flip_prefix_exact_cutoff_unseen_tail_and_pinned_copy(self):
        data = fixture()
        case = await self.open(data)
        chart = case.chart
        self.assertEqual(chart["cutoff"], "2026-10-16T14:00:00Z")
        self.assertEqual(chart["contract"], "ESZ6")
        self.assertEqual(chart["spot"], 5000)
        self.assertTrue(chart["synthetic"])
        self.assertEqual(len(chart["prices"]), 7)
        self.assertNotIn("evidence", chart)
        self.assertEqual(case.evidence["levels"][0]["price"], 5000)
        self.assertTrue(any(l["id"] == "or30_high" for l in chart["levels"]))
        data[-1]["price"] = 9000
        other = await self.open(data, "2026-10-16T07:00")
        self.assertEqual(other.chart, chart)
        self.assertEqual(other.evidence, case.evidence)
        self.assertEqual((await case.evaluate(9000))["actual"], "no_test")
        self.assertEqual((await other.evaluate(9000))["actual"], "tests")
        visit = await case.evaluate(5001)
        self.assertEqual(visit["actual"], "tests")
        self.assertEqual(visit["first_test"]["price"], 5001.25)
        self.assertEqual((await case.evaluate(5000))["actual"], "no_test")
        case.close()
        with self.assertRaises(ValueError):
            await case.evaluate(5000)

    async def test_overnight_start_selects_the_following_regular_open(self):
        data = fixture(gamma=False)
        data.insert(0, {**data[0], "event_time": "2026-10-15T22:00:00Z"})
        case = await self.open(data)
        self.assertEqual(case.chart["cutoff"], "2026-10-16T14:00:00Z")
        self.assertTrue(any(text.startswith("Overnight:") for text in case.chart["unavailable"]))

    async def test_unavailable_gex_and_trusted_sizes(self):
        data = fixture("NQ", gamma=False)
        for tick in data:
            tick.update(volume=10, volume_semantics="incremental", price_source="futures_trade")
        case = await self.open(data, symbol="NQ")
        self.assertEqual(case.evidence["levels"], [])
        self.assertEqual(case.chart["spot"], 20000)
        self.assertTrue(any(l["id"] == "vwap" for l in case.chart["levels"]))
        data[0]["price_source"] = "databento_bbo_1s_midpoint"
        quotes = await self.open(data, symbol="NQ")
        self.assertFalse(any(l["id"] == "vwap" for l in quotes.chart["levels"]))
        self.assertEqual((await quotes.evaluate(20002.5))["actual"], "tests")
        unlinked = fixture()
        unlinked[4].pop("underlying_contract_id")
        self.assertFalse((await self.open(unlinked)).evidence["levels"])

    async def test_incomplete_window_invalidates_even_an_early_touch(self):
        for failure in ("gap", "switch", "backwards", "ends"):
            data = fixture(gamma=False)
            if failure == "gap":
                del data[-2]
            elif failure == "switch":
                data[-2]["contract_id"] = "ESH7"
            elif failure == "backwards":
                data[-2]["event_time"] = data[1]["event_time"]
            else:
                data.pop()
            case = await self.open(data)
            result = await case.evaluate(5001.25)
            self.assertIsNone(result["actual"], failure)
            self.assertIsNone(result["first_test"])
            self.assertTrue(result["reason"])

    async def test_binding_prefix_order_contract_freshness_and_dst(self):
        data = fixture()
        path, _ = await write_saved_flip_fixture(self.root, data)
        with self.assertRaises(ValueError):
            await baseline.prepare(path, "ES", "a" * 64, "")
        for cutoff in ("2026-11-01T01:30", "2026-03-08T02:30", "2026-10-16T08:00", "07:00"):
            with self.assertRaises(ValueError):
                await self.open(data, cutoff)
        for mutation in ({"contract_id": "ESU6"}, {"event_time": data[0]["event_time"]}):
            modified = fixture()
            modified[3].update(mutation)
            with self.assertRaises(ValueError):
                await self.open(modified)

    async def test_sample_is_display_only_and_nanoseconds_are_strict(self):
        data = fixture(gamma=False)
        data.insert(7, {**data[6], "event_time": "2026-10-16T14:00:00.000000001Z", "price": 5011})
        with patch.object(baseline, "MAX_CHART_POINTS", 3):
            case = await self.open(data)
        self.assertEqual(len(case.chart["prices"]), 3)
        self.assertEqual(case.chart["prices"][-1]["price"], 5000)
        self.assertEqual((await case.evaluate(5011))["first_test"]["as_of"], data[7]["event_time"])

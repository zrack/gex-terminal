"""Saved futures decision briefs lock two choices and reproduce the observed wall test."""

import asyncio
from datetime import datetime, timedelta
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from aiohttp import ClientSession

from gex_terminal import wind_tunnel_decision_brief as brief
from gex_terminal.wind_tunnel_cli import parser, run
from gex_terminal.wind_tunnel_saved_replay import SavedReplay
from gex_terminal.wind_tunnel_server import ReceiptError, start_server
from tests.test_wind_tunnel_blind_review import FLIP_CUTOFF, reproduce_with_captures
from tests.test_wind_tunnel_saved_investigation import saved_flip_events, write_saved_flip_fixture


def events(prices, *, identified=True, symbol="ES"):
    tick, put, call, *_ = saved_flip_events(symbol)
    if identified:
        tick = {**tick, "contract_id": f"{symbol}Z6"}
        put, call = ({**event, "underlying_contract_id": tick["contract_id"]} for event in (put, call))
    cutoff = datetime.fromisoformat(FLIP_CUTOFF)
    return [tick, put, call, *[
        {**tick, "event_time": (cutoff + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z"),
         "price": price} for seconds, price in prices
    ]]


class DecisionBriefTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    async def open_decision(self, messages, symbol="ES"):
        path, _ = await write_saved_flip_fixture(self.directory, messages, symbol=symbol)
        replay = SavedReplay(path, symbol=symbol)
        self.addCleanup(replay.close)
        return brief.DecisionBrief(replay)

    async def test_blind_cutoff_driver_and_one_locked_forecast(self):
        decision = await self.open_decision(events([(0, 5000), (1500, 5004), (1800, 5000.25), (1801, 5077)]))
        with patch.object(brief, "observe_prices", side_effect=AssertionError("early reveal")):
            state = await decision.status()
            self.assertEqual(set(state), {"brief", "commit", "stage"})
            b = state["brief"]
            self.assertEqual((b["level"], b["distance_ticks"], b["sign_after"]), (5000, 0, 1))
            self.assertEqual(b["without_update"]["net_sign"], -1)
            self.assertEqual(b["driver"]["contract_id"], "call-5000")
            self.assertEqual(b["models"]["open_interest"]["status"], "no_data")
            self.assertNotIn("5077", json.dumps(state))
            with self.assertRaises(ValueError):
                await decision.submit("pass", None)
            self.assertIsNone(decision.commit)
        result = await decision.submit("pass", "tests")
        self.assertEqual(result["outcome"]["first_test"]["sequence"], 5)
        self.assertIs(result["outcome"]["correct"], True)
        self.assertEqual(result["outcome"]["high"], 5004)
        self.assertEqual(await decision.submit("pass", "tests"), result)
        with self.assertRaisesRegex(ValueError, "already committed"):
            await decision.submit("watch", "tests")

    async def test_no_test_requires_observed_coverage_and_does_not_interpolate(self):
        # Prices jump across the band without an observation inside it.
        data = events([(i, 5002 if i % 600 else 4999) for i in range(300, 1801, 300)] + [(1801, 5000)])
        d = await self.open_decision(data)
        o = (await d.submit("watch", "tests"))["outcome"]
        self.assertEqual((o["actual"], o["correct"], o["largest_gap_seconds"]), ("no_test", False, 300))
        self.assertIsNone(o["first_test"])
        for rows, reason in (([(1800, 5002)], "five minutes"), ([(60, 5002)], "ends before"),
                             ([(1801, 5000)], "No matching")):
            with self.subTest(reason=reason):
                decision = await self.open_decision(events(rows))
                out = (await decision.submit("pass", "no_test"))["outcome"]
                self.assertIsNone(out["correct"])
                self.assertIn(reason, out["reason"])

    async def test_contract_identity_and_dense_path(self):
        unidentified = await self.open_decision(events([(100, 5000)], identified=False))
        o = (await unidentified.submit("watch", "tests"))["outcome"]
        self.assertIsNone(o["correct"])
        self.assertIn("identify", o["reason"])
        messages = events([(10, 5004), (20, 4998), (30, 5000), (40, 5007), (50, 5003), (1800, 5002)])
        with patch("gex_terminal.wind_tunnel_blind_replay.MAX_PRICE_PATH_POINTS", 2):
            d = await self.open_decision(messages)
            o = (await d.submit("pass", "tests"))["outcome"]
            self.assertEqual(o["first_test"]["price"], 5000)
            self.assertEqual(o["sampling"], "observed_minute_extrema")
            self.assertNotIn(o["first_test"], o["price_path"])
        rolled = await self.open_decision([*messages[:-1], {**messages[-1], "contract_id": "ESH7"}])
        self.assertIsNone((await rolled.submit("watch", "tests"))["outcome"]["actual"])

    async def test_nanosecond_window_and_recorded_midpoint(self):
        data = events([(1800, 5001), (1800, 5000.25), (1800, 5000)])
        for event in data:
            if event["type"] == "underlying_tick":
                event["price_source"] = "databento_bbo_1s_midpoint"
        data[2]["event_time"] = "2026-10-18T15:30:02.000000613Z"
        for event, fraction in zip(data[3:], ("612", "613", "614")):
            event["event_time"] = "2026-10-18T16:00:02.000000" + fraction + "Z"
        d = await self.open_decision(data)
        result = await d.submit("watch", "tests")
        self.assertEqual(result["brief"]["cutoff"], data[2]["event_time"])
        self.assertIn("midpoint", result["brief"]["price_basis"])
        o = result["outcome"]
        self.assertEqual(o["observations"], 2)
        self.assertEqual(o["first_test"]["as_of"], data[4]["event_time"])

    async def test_nq_brief_uses_capture_level_driver_and_tick_band(self):
        data = events([(0, 20000), (80, 20007), (1800, 19999.75), (1801, 20099)], symbol="NQ")
        data[0]["price"] += 1.5
        decision = await self.open_decision(data, "NQ")
        with patch.object(brief, "observe_prices", side_effect=AssertionError("outcome leaked")):
            state = await decision.status()
            self.assertEqual(set(state), {"stage", "brief", "commit"})
            b = state["brief"]
            self.assertEqual((b["symbol"], b["underlying_contract_id"]), ("NQ", "NQZ6"))
            self.assertEqual((b["level"], b["distance_ticks"], b["test_rule"]["tick_size"]), (20000, -6, 0.25))
            self.assertEqual((b["sign_after"], b["without_update"]["net_sign"]), (1, -1))
            self.assertEqual((b["driver"]["contract_id"], b["event"]["contract_id"]), ("call-20000", "call-20000"))
            self.assertEqual(b["models"]["raw_trade_volume"]["summary"]["gamma_wall"], 20000)
            self.assertNotIn("20099", json.dumps(state))
            with self.assertRaises(ValueError):
                await decision.submit(None, "tests")
            self.assertIsNone(decision.commit)
        o = (await decision.submit("pass", "tests"))["outcome"]
        self.assertEqual((o["first_test"]["price"], o["first_test"]["as_of"]), (19999.75, o["target"]))
        self.assertIs(o["correct"], True)
        with self.assertRaisesRegex(ValueError, "already committed"):
            await decision.submit("pass", "no_test")

    async def test_nq_coverage_distinguishes_no_test_and_missing_prices(self):
        for prices, expected in (([(s, 20000.5) for s in range(300, 1801, 300)], True),
                                 ([(1800, 20000.5)], None)):
            with self.subTest(expected=expected):
                d = await self.open_decision(events(prices, symbol="NQ"), "NQ")
                o = (await d.submit("watch", "no_test"))["outcome"]
                self.assertIs(o["correct"], expected)
                if expected is None:
                    self.assertIn("Matching NQ prices", o["reason"])

    async def test_cli_binds_decision_briefs_to_distinct_captures_and_selected_sequences(self):
        launch = ["serve", "--decision-brief"]
        for args in ([], ["--saved-es-capture", "one", "--saved-es-capture", "two", "--saved-es-capture", "three"],
                     ["--saved-nq-capture", "one", "--comparison-flip-sequence", "5"],
                     ["--saved-es-capture", "one", "--saved-nq-capture", "one"]):
            with self.subTest(args=args), self.assertRaises(ReceiptError):
                await run(parser().parse_args([*launch, *args]))
        args = [*launch, "--saved-nq-capture", "two", "--saved-es-capture", "one", "--flip-sequence", "71"]
        with patch("gex_terminal.wind_tunnel_cli.serve_window") as serve:
            self.assertEqual(await run(parser().parse_args(args)), 0)
            pair = serve.await_args.kwargs["decision_briefs"]
            self.assertEqual([(s, d.replay.symbol, d.sequence) for s, d in pair.items()],
                             [("ES", "ES", 71), ("NQ", "NQ", None)])
        for symbol in ("ES", "NQ"):
            flag = f"--saved-{symbol.lower()}-capture"
            other = self.directory / symbol
            other.mkdir()
            left, digest = await write_saved_flip_fixture(self.directory, events([], symbol=symbol), symbol=symbol)
            right, digest2 = await write_saved_flip_fixture(other, events([(2, 6000)], symbol=symbol), symbol=symbol)
            args = [*launch, flag, str(left), flag, str(right), "--flip-sequence", "2", "--comparison-flip-sequence", "7"]
            with patch("gex_terminal.wind_tunnel_cli.serve_window") as serve:
                self.assertEqual(await run(parser().parse_args(args)), 0)
                pair = serve.await_args.kwargs["decision_briefs"]
                self.assertEqual([(slot, d.replay.capture_sha256, d.sequence) for slot, d in pair.items()],
                                 [("left", digest, 2), ("right", digest2, 7)])
            right.write_bytes(left.read_bytes())
            with self.assertRaisesRegex(ReceiptError, "different saved captures"):
                await run(parser().parse_args(args))

    async def test_switching_while_es_reveals_keeps_nq_blind_and_receipts_separate(self):
        api = "/api/decision-brief"
        paths = {}
        for symbol, price in (("ES", 5000), ("NQ", 20000)):
            paths[symbol], _ = await write_saved_flip_fixture(
                self.directory, events([(90, price)], symbol=symbol), symbol=symbol)

        async def open_pair():
            pair = {s: brief.DecisionBrief(SavedReplay(path, symbol=s)) for s, path in paths.items()}
            runner, url = await start_server(self.directory / "receipts", port=0, decision_briefs=pair)
            self.addAsyncCleanup(runner.cleanup)
            origin, capability = url.split("/#cap=")
            client = ClientSession(base_url=origin, headers={"X-GEX-Capability": capability})
            self.addAsyncCleanup(client.close)
            return client

        client = await open_pair()
        es, nq = {"symbol": "ES"}, {"symbol": "NQ"}
        for query in ("", "?symbol=CL", "?symbol=ES&symbol=NQ"):
            self.assertEqual((await client.get(api + query)).status, 400)
            self.assertEqual((await client.post(api + "/commit" + query,
                             json={"attention": "watch", "forecast": "tests"})).status, 400)

        entered, release = asyncio.Event(), asyncio.Event()
        observe = brief.observe_prices

        async def paused(replay, snapshot):
            entered.set()
            await release.wait()
            return await observe(replay, snapshot)

        with patch.object(brief, "observe_prices", paused):
            pending = asyncio.ensure_future(client.post(api + "/commit", params=es,
                                            json={"attention": "watch", "forecast": "tests"}))
            try:
                await asyncio.wait_for(entered.wait(), 10)
                state = await (await client.get(api, params=nq)).json()
                self.assertEqual(state["stage"], "blind")
                self.assertIsNone(state["commit"])
                self.assertNotIn("outcome", state)
                self.assertEqual((await client.get(api, params=es)).status, 429)
            finally:
                release.set()
                response = await pending
        es_state = await response.json()
        self.assertEqual(es_state["stage"], "revealed")
        es_id = (await (await client.post(api + "/save", params=es, json={"name": "ES hit"})).json())["id"]
        self.assertEqual((await (await client.get(api + "/receipts", params=nq)).json())["receipts"], [])
        self.assertEqual((await client.get(f"{api}/receipts/{es_id}/export", params=nq)).status, 400)
        self.assertEqual((await client.post(api + "/reopen", params=nq, json={"id": es_id})).status, 400)
        self.assertNotIn("outcome", await (await client.get(api, params=nq)).json())
        nq_state = await (await client.post(api + "/commit", params=nq,
                          json={"attention": "pass", "forecast": "no_test"})).json()
        self.assertFalse(nq_state["outcome"]["correct"])
        nq_id = (await (await client.post(api + "/save", params=nq, json={"name": "NQ miss"})).json())["id"]

        fresh = await open_pair()
        for params, receipt_id, original in ((es, es_id, es_state), (nq, nq_id, nq_state)):
            with self.subTest(market=params["symbol"]):
                state = await (await fresh.get(api, params=params)).json()
                self.assertNotIn("outcome", state)
                rows = (await (await fresh.get(api + "/receipts", params=params)).json())["receipts"]
                self.assertEqual([r["id"] for r in rows], [receipt_id])
                self.assertNotIn("name", rows[0])
                restored = await (await fresh.post(api + "/reopen", params=params, json={"id": receipt_id})).json()
                self.assertEqual(restored, {**original, "receipt_sha256": receipt_id})
                self.assertEqual((await fresh.get(f"{api}/receipts/{receipt_id}/export", params=params)).status, 200)

    async def test_receipt_reopens_in_fresh_window_and_cli_recalculates(self):
        await self.check_receipt_round_trip("ES", 5000)

    async def test_nq_receipt_reopens_in_fresh_window_and_cli_recalculates(self):
        await self.check_receipt_round_trip("NQ", 20000)

    async def check_receipt_round_trip(self, symbol, strike):
        path, sha = await write_saved_flip_fixture(self.directory, events([(90, strike + 0.25)], symbol=symbol),
                                                  symbol=symbol)
        workspace = self.directory / "receipts"

        async def window(capture=path, market=symbol):
            decision = brief.DecisionBrief(SavedReplay(capture, symbol=market))
            runner, url = await start_server(workspace, port=0, decision_brief=decision)
            self.addAsyncCleanup(runner.cleanup)
            origin, capability = url.split("/#cap=")
            client = ClientSession(base_url=origin, headers={"X-GEX-Capability": capability})
            self.addAsyncCleanup(client.close)
            return client

        api = "/api/decision-brief"
        client = await window()
        self.assertEqual((await client.post(api + "/save", json={"name": "early"})).status, 400)
        self.assertEqual((await client.post(api + "/commit", json={"attention": "watch"})).status, 400)
        after = await (await client.post(api + "/commit", json={"attention": "watch", "forecast": "no_test"})).json()
        self.assertIs(after["outcome"]["correct"], False)
        body = {"name": "The wall was tested"}
        receipt_id = (await (await client.post(api + "/save", json=body)).json())["id"]
        self.assertEqual((await (await client.post(api + "/save", json=body)).json())["id"], receipt_id)
        exported = await client.get(f"{api}/receipts/{receipt_id}/export")
        self.assertIn(f"{symbol.lower()}-decision-brief.json", exported.headers["Content-Disposition"])
        receipt = await exported.json()
        self.assertEqual(receipt["result"]["brief"]["symbol"], symbol)
        artifact = self.directory / "export.json"
        artifact.write_text(json.dumps(receipt))
        fresh = await window()
        inventory = await (await fresh.get(api + "/receipts")).json()
        self.assertNotIn("name", inventory["receipts"][0])
        self.assertEqual((await fresh.get(f"{api}/receipts/{receipt_id}/export")).status, 400)
        restored = await (await fresh.post(api + "/reopen", json={"id": receipt_id})).json()
        self.assertEqual(restored["outcome"], after["outcome"])
        self.assertEqual(restored["commit"], after["commit"])
        reproduced = await reproduce_with_captures(artifact, [(symbol, path)])
        self.assertEqual(reproduced.returncode, 0, reproduced.stderr)
        self.assertEqual(json.loads(reproduced.stdout)["result"], receipt["result"])
        other_market = "ES" if symbol == "NQ" else "NQ"
        cross, _ = await write_saved_flip_fixture(self.directory, symbol=other_market)
        other_window = await window(cross, other_market)
        self.assertEqual((await (await other_window.get(api + "/receipts")).json())["receipts"], [])
        self.assertEqual((await other_window.post(api + "/reopen", json={"id": receipt_id})).status, 400)
        self.assertEqual((await (await other_window.get(api)).json())["stage"], "blind")
        wrong_market = await reproduce_with_captures(artifact, [(other_market, cross)])
        self.assertNotEqual(wrong_market.returncode, 0)
        self.assertIn(f"--saved-{symbol.lower()}-capture", wrong_market.stderr)

        other, _ = await write_saved_flip_fixture(self.directory, events([(1500, strike + 30)], symbol=symbol),
                                                  symbol=symbol)
        wrong = await reproduce_with_captures(artifact, [(symbol, other)])
        self.assertNotEqual(wrong.returncode, 0)
        self.assertEqual(receipt["request"]["capture_sha256"], sha)

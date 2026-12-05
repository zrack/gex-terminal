"""A single server with independent saved ES and NQ scorecards."""

import asyncio
import json
from contextlib import AsyncExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from aiohttp import ClientSession

from gex_terminal.wind_tunnel_cli import parser, run
from gex_terminal.wind_tunnel_server import ReceiptError, start_server
from gex_terminal.wind_tunnel_two_pass import TwoPassScorecard
from gex_terminal.wind_tunnel_watch_scorecard import WatchScorecard
from tests.test_wind_tunnel_blind_review import reproduce_with_captures
from tests.test_wind_tunnel_decision_brief import events, write_saved_flip_fixture


class ScorecardSwitchingTests(unittest.IsolatedAsyncioTestCase):
    base = "/api/watch-scorecard"

    async def asyncSetUp(self):
        self.stack = await self.enterAsyncContext(AsyncExitStack())
        self.root = Path(self.stack.enter_context(TemporaryDirectory()))
        self.captures = {}
        for symbol, wall in (("ES", 5000), ("NQ", 20000)):
            paths = {}
            for i in range(3):
                folder = self.root / symbol / str(i)
                folder.mkdir(parents=True)
                prices = [(100, wall)] if i == 0 else [(t, wall + 5) for t in range(300, 1801, 300)]
                data = events(prices, symbol=symbol)
                data[0]["price"] += i
                path, key = await write_saved_flip_fixture(folder, data, symbol=symbol)
                paths[key] = path
            self.captures[symbol] = paths

    async def window(self, mode):
        studies = {s: mode(paths, symbol=s) for s, paths in self.captures.items()}
        for study in studies.values():
            self.stack.callback(study.close)
        runner, url = await start_server(self.root / "receipts", port=0, watch_scorecards=studies)
        self.stack.push_async_callback(runner.cleanup)
        u = urlsplit(url)
        client = await self.stack.enter_async_context(ClientSession(
            base_url=f"{u.scheme}://{u.netloc}", headers={"X-GEX-Capability": u.fragment.removeprefix("cap=")}))
        return client, studies

    async def api(self, client, symbol, path="", body=None, status=200):
        url = self.base + path + "?symbol=" + symbol
        request = client.get(url) if body is None else client.post(url, json=body)
        async with request as response:
            result = await response.json()
            self.assertEqual(response.status, status, result)
            return result

    async def check_switching(self, mode):
        client, _ = await self.window(mode)
        fresh, _ = await self.window(mode)
        staged = mode is TwoPassScorecard
        committed, ids = {}, {}
        for symbol, budget in (("ES", 1), ("NQ", 2)):
            keys = list(self.captures[symbol])
            state = await self.api(client, symbol, "/start", {"captures": keys, "budget": budget})
            self.assertEqual(state["stage"], "distance" if staged else "blind")
            self.assertEqual(state["symbol"], symbol)
            self.assertEqual(set(state["cases"]), set(keys))
            self.assertIsNone(state["result"])
            if staged:
                self.assertTrue(all("contributions" not in c for c in state["cases"].values()))
            first = {k: {"attention": "watch" if i < budget else "pass", "forecast": "tests"}
                     for i, k in enumerate(keys)}
            body = {"study_id": state["study_id"], "calls": first}
            if staged:
                evidence = await self.api(client, symbol, "/first-read", body)
                self.assertIsNone(evidence["result"])
                self.assertTrue(all(c["contributions"] for c in evidence["cases"].values()))
                final = {k: dict(call) for k, call in first.items()}
                final[keys[0]]["attention"] = "pass"
                final[keys[budget]]["attention"] = "watch"
                body = {**body, "calls": final, "first_sha256": evidence["first_sha256"],
                        "pairs": {keys[budget]: keys[0]}}
            committed[symbol] = body
        await self.api(client, "NQ", "/submit", committed["ES"], 400)
        results = {}
        for symbol, budget in (("ES", 1), ("NQ", 2)):
            s = await self.api(client, symbol, "/submit", committed[symbol])
            result = results[symbol] = s["result"]
            self.assertEqual(result["request"]["budget"], budget)
            self.assertEqual(result["closest"]["selected"], budget)
            self.assertEqual(result["operator"]["selected"], budget)
            self.assertEqual(set(result["cases"]), set(self.captures[symbol]))
            if staged:
                self.assertEqual(result["swaps"][0]["delta"], -1)
            ids[symbol] = (await self.api(client, symbol, "/save", {"name": symbol}))["receipt_id"]
            if symbol == "ES":
                nq = await self.api(client, "NQ")
                self.assertIsNone(nq["result"])
                self.assertEqual(nq["receipts"], [])
                await self.api(client, "NQ", "/reopen", {"id": ids["ES"]}, 400)
        self.assertNotEqual(ids["ES"], ids["NQ"])
        for symbol, other in (("NQ", "ES"), ("ES", "NQ")):
            state = await self.api(fresh, symbol)
            self.assertEqual([r["id"] for r in state["receipts"]], [ids[symbol]])
            await self.api(fresh, symbol, "/reopen", {"id": ids[other]}, 400)
            state = await self.api(fresh, symbol, "/reopen", {"id": ids[symbol]})
            self.assertEqual(state["result"], results[symbol])
            await self.api(fresh, symbol, f"/receipts/{ids[other]}/export", status=400)
            self.assertEqual((await self.api(fresh, symbol, f"/receipts/{ids[symbol]}/export"))["result"], results[symbol])

    async def test_watch_switching(self):
        await self.check_switching(WatchScorecard)

    async def test_two_pass_switching(self):
        await self.check_switching(TwoPassScorecard)

    async def test_market_routes_and_concurrent_loads(self):
        client, studies = await self.window(TwoPassScorecard)
        for query in ("", "?symbol=ES&symbol=NQ", "?symbol=RTY", "?symbol=NQ&extra=ES"):
            async with client.get(self.base + query) as response:
                self.assertEqual(response.status, 400)
        entered, release = asyncio.Event(), asyncio.Event()
        async def slow_start(*_):
            entered.set()
            await release.wait()
        with patch.object(studies["ES"], "start", side_effect=slow_start):
            first = asyncio.create_task(self.api(client, "ES", "/start", {"captures": list(self.captures["ES"]), "budget": 1}))
            try:
                await asyncio.wait_for(entered.wait(), 5)
                self.assertEqual((await self.api(client, "NQ"))["symbol"], "NQ")
                await self.api(client, "ES", status=429)
            finally:
                release.set()
                await first

    async def test_launch_groups_captures_by_market(self):
        flags = [v for s, paths in self.captures.items() for path in paths.values()
                 for v in (f"--saved-{s.lower()}-capture", str(path))]
        for option, kind in (("--watch-scorecard", WatchScorecard), ("--two-pass-scorecard", TwoPassScorecard)):
            args = ["serve", option]
            with self.subTest(mode=option), patch("gex_terminal.wind_tunnel_cli.serve_window") as launch:
                await run(parser().parse_args(args + flags))
                studies = launch.await_args.kwargs["watch_scorecards"]
                self.assertEqual({s: study.paths for s, study in studies.items()}, self.captures)
                self.assertTrue(all(type(study) is kind for study in studies.values()))
                with self.assertRaises(ReceiptError):
                    await run(parser().parse_args(args + flags[:8]))

    async def check_comparison(self, mode):
        client, _ = await self.window(mode)
        pair = self.base + "/comparison"

        async def action(route, body=None, *, window=client, status=200):
            operation = window.get(pair + route) if body is None else window.post(pair + route, json=body)
            async with operation as response:
                data = await response.json()
                self.assertEqual(response.status, status, data)
                return data

        results, inputs = {}, []
        self.assertFalse((await action(""))["ready"])
        await action("/save", {"name": "premature"}, status=400)
        for symbol, budget in (("ES", 1), ("NQ", 2)):
            keys = list(self.captures[symbol])[:2 if symbol == "ES" else 3]
            inputs.extend((symbol, self.captures[symbol][key]) for key in keys)
            state = await self.api(client, symbol, "/start", {"captures": keys, "budget": budget})
            calls = {key: {"attention": "watch" if i < budget else "pass", "forecast": "tests"}
                     for i, key in enumerate(keys)}
            body = {"study_id": state["study_id"], "calls": calls}
            if mode is TwoPassScorecard:
                self.assertEqual(state["stage"], "distance")
                evidence = await self.api(client, symbol, "/first-read", body)
                self.assertIsNone(evidence["result"])
                calls[keys[0]]["attention"] = "pass"
                calls[keys[-1]]["attention"] = "watch"
                body.update(first_sha256=evidence["first_sha256"], pairs={keys[-1]: keys[0]})
            if symbol == "NQ":
                self.assertFalse((await action(""))["ready"])
                await action("/save", {"name": "one side only"}, status=400)
            results[symbol] = (await self.api(client, symbol, "/submit", body))["result"]
        saved = await action("/save", {"name": "Both markets"})
        rid = saved["receipt_id"]
        self.assertEqual((await action("/save", {"name": "Retry"}))["receipt_id"], rid)
        receipt = await action("/receipts/" + rid + "/export")
        self.assertEqual(receipt["kind"], "scorecard-comparison")
        for symbol, result in results.items():
            self.assertEqual(receipt["result"][symbol.lower()], result)
        artifact = self.root / "comparison.json"
        artifact.write_text(json.dumps(receipt))
        check = await reproduce_with_captures(artifact, list(reversed(inputs)))
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertEqual(json.loads(check.stdout)["status"], "verified")
        for bad in (inputs[:-1], [*inputs, ("ES", list(self.captures["ES"].values())[-1])],
                    [("NQ" if s == "ES" else "ES", p) for s, p in inputs]):
            self.assertNotEqual((await reproduce_with_captures(artifact, bad)).returncode, 0)

        blind, _ = await self.window(mode)
        await self.api(blind, "ES", "/start", {"captures": list(self.captures["ES"])[:2], "budget": 1})
        self.assertEqual((await action("", window=blind))["receipts"], [])
        await action("/reopen", {"id": rid}, window=blind, status=400)
        await action("/receipts/" + rid + "/export", window=blind, status=400)
        other, _ = await self.window(WatchScorecard if mode is TwoPassScorecard else TwoPassScorecard)
        self.assertEqual((await action("", window=other))["receipts"], [])
        await action("/reopen", {"id": rid}, window=other, status=400)

        fresh, _ = await self.window(mode)
        self.assertEqual([r["id"] for r in (await action("", window=fresh))["receipts"]], [rid])
        bad_capture = next(iter(self.captures["NQ"].values()))
        original = bad_capture.read_bytes()
        bad_capture.write_bytes(original + b"invalid")
        await action("/reopen", {"id": rid}, window=fresh, status=400)
        for symbol in results:
            self.assertEqual((await self.api(fresh, symbol))["stage"], "setup")
        bad_capture.write_bytes(original)
        restored = await action("/reopen", {"id": rid}, window=fresh)
        for symbol, result in results.items():
            self.assertEqual(restored["markets"][symbol]["result"], result)
            self.assertIsNone(restored["markets"][symbol]["receipt_id"])
        self.assertEqual(await action("/receipts/" + rid + "/export", window=fresh), receipt)

    async def test_one_pass_comparison_receipt(self):
        await self.check_comparison(WatchScorecard)

    async def test_two_pass_comparison_receipt(self):
        await self.check_comparison(TwoPassScorecard)

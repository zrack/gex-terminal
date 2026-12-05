"""Set identity, blind gates and exact replay for same-market scorecard comparisons."""

from contextlib import AsyncExitStack
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from aiohttp import ClientSession

from gex_terminal.wind_tunnel_cli import parser, run, saved_study_pair_captures
from gex_terminal.wind_tunnel_server import ReceiptError, start_server
from gex_terminal.wind_tunnel_two_pass import TwoPassScorecard
from gex_terminal.wind_tunnel_watch_scorecard import WatchScorecard
from tests.test_wind_tunnel_decision_brief import events, write_saved_flip_fixture


class ScorecardSetTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.stack = await self.enterAsyncContext(AsyncExitStack())
        self.root = Path(self.stack.enter_context(TemporaryDirectory()))

    async def captures(self, symbol, side):
        wall = 5000 if symbol == "ES" else 20000
        paths = {}
        for index, tested in enumerate((False, True) if side == "a" else (True, False, False)):
            folder = self.root / symbol / side / str(index)
            folder.mkdir(parents=True, exist_ok=True)
            prices = [(90, wall)] if tested else [(t, wall + 5) for t in range(300, 1801, 300)]
            messages = events(prices, symbol=symbol)
            messages[0]["price"] += index + (0 if side == "a" else 3)
            path, key = await write_saved_flip_fixture(folder, messages, symbol=symbol)
            paths[key] = path
        return paths

    def flags(self, groups):
        return [part for side, paths in groups.items() for path in reversed(list(paths.values()))
                for part in (f"--study-{side}-capture", str(path))]

    async def window(self, mode, groups):
        cls = TwoPassScorecard if mode == "two-pass-scorecard" else WatchScorecard
        verified = await saved_study_pair_captures({s: list(p.values()) for s, p in groups.items()}, scorecards=True)
        studies = {s: cls(paths, symbol=symbol) for s, (symbol, paths) in verified.items()}
        for study in studies.values():
            self.stack.callback(study.close)
        runner, url = await start_server(self.root / "receipts", port=0, watch_scorecards=studies)
        self.stack.push_async_callback(runner.cleanup)
        u = urlsplit(url)
        return await self.stack.enter_async_context(ClientSession(
            base_url=f"{u.scheme}://{u.netloc}", headers={"X-GEX-Capability": u.fragment.removeprefix("cap=")}))

    async def api(self, client, route, body=None, status=200):
        path = "/api/watch-scorecard" + route
        op = client.get(path) if body is None else client.post(path, json=body)
        async with op as response:
            data = await response.json()
            self.assertEqual(response.status, status, data)
            return data

    async def compare(self, mode, symbols):
        groups = {side: await self.captures(symbol, side) for side, symbol in zip(("a", "b"), symbols)}
        client = await self.window(mode, groups)
        staged = mode == "two-pass-scorecard"
        expected = {}
        frozen = {}
        for side, budget in (("a", 1), ("b", 2)):
            state = await self.api(client, "/start?set=" + side, {"captures": list(groups[side]), "budget": budget})
            frozen[side] = state["study_id"]
            self.assertEqual(state["stage"], "distance" if staged else "blind")
        for side, budget in (("a", 1), ("b", 2)):
            keys = list(groups[side])
            calls = {key: {"attention": "watch" if i < budget else "pass", "forecast": "tests"}
                     for i, key in enumerate(keys)}
            body = {"study_id": frozen[side], "calls": calls}
            if staged:
                evidence = await self.api(client, "/first-read?set=" + side, body)
                self.assertIsNone(evidence["result"])
                body.update(first_sha256=evidence["first_sha256"], pairs={keys[-1]: keys[0]})
            calls[keys[0]]["attention"] = "pass"
            calls[keys[-1]]["attention"] = "watch"
            result = (await self.api(client, "/submit?set=" + side, body))["result"]
            delta = 1 if side == "a" else -1
            self.assertEqual(result["operator"]["caught"] - result["closest"]["caught"], delta)
            self.assertEqual(result["closest"]["selected"], budget)
            self.assertTrue(result["cases"][keys[0]]["outcome"]["price_path"])
            if staged:
                self.assertEqual(result["swaps"][0]["delta"], delta)
            expected[side] = result
            if side == "a":
                blind = await self.api(client, "?set=b")
                self.assertIsNone(blind["result"])
                self.assertNotIn("price_path", json.dumps(blind))
                if staged:
                    self.assertNotIn("contributions", json.dumps(blind))
                await self.api(client, "/submit?set=b", body, 400)
                await self.api(client, "/comparison/save", {"name": "Early"}, 400)
        saved = await self.api(client, "/comparison/save", {"name": "Two session sets"})
        rid = saved["receipt_id"]
        files = [path.stem for path in (self.root / "receipts").glob("*.json") if not path.name.startswith(".")]
        self.assertEqual(files, [rid])
        receipt = await self.api(client, "/comparison/receipts/" + rid + "/export")
        self.assertEqual(receipt["kind"], "scorecard-set-comparison")
        for side in groups:
            self.assertEqual(receipt["result"][side], expected[side])
        artifact = self.root / "export.json"
        artifact.write_text(json.dumps(receipt))
        report = self.root / "report.json"
        await run(parser().parse_args(["verify", str(artifact), "--output", str(report), *self.flags(groups)]))
        self.assertEqual(json.loads(report.read_text())["status"], "verified")
        swapped = {"a": groups["b"], "b": groups["a"]}
        with self.assertRaises(ReceiptError):
            await run(parser().parse_args(["reproduce", str(artifact), *self.flags(swapped)]))
        missing = {"a": groups["a"], "b": dict(list(groups["b"].items())[1:])}
        with self.assertRaises(ReceiptError):
            await run(parser().parse_args(["verify", str(artifact), *self.flags(missing)]))
        wrong = await self.window(mode, swapped)
        self.assertEqual((await self.api(wrong, "/comparison"))["receipts"], [])
        await self.api(wrong, "/comparison/reopen", {"id": rid}, 400)
        active = await self.window(mode, groups)
        await self.api(active, "/start?set=b", {"captures": list(groups["b"]), "budget": 2})
        self.assertEqual((await self.api(active, "/comparison"))["receipts"], [])
        await self.api(active, "/comparison/reopen", {"id": rid}, 400)
        await self.api(active, "/comparison/receipts/" + rid + "/export", status=400)
        fresh = await self.window(mode, groups)
        original = next(iter(groups["b"].values()))
        data = original.read_bytes()
        original.write_bytes(data + b"changed")
        await self.api(fresh, "/comparison/reopen", {"id": rid}, 400)
        for side in groups:
            self.assertEqual((await self.api(fresh, "?set=" + side))["stage"], "setup")
        original.write_bytes(data)
        restored = await self.api(fresh, "/comparison/reopen", {"id": rid})
        self.assertEqual({s: p["result"] for s, p in restored["sets"].items()}, expected)

    async def test_watch_es_sets(self):
        await self.compare("watch-scorecard", ("ES", "ES"))

    async def test_watch_nq_sets(self):
        await self.compare("watch-scorecard", ("NQ", "NQ"))

    async def test_two_pass_es_sets(self):
        await self.compare("two-pass-scorecard", ("ES", "ES"))

    async def test_two_pass_nq_sets(self):
        await self.compare("two-pass-scorecard", ("NQ", "NQ"))

    async def test_mixed_market_pair_in_reverse_market_order(self):
        await self.compare("two-pass-scorecard", ("NQ", "ES"))

    async def test_two_es_sets_do_not_share_a_lock(self):
        groups = {s: await self.captures("ES", s) for s in ("a", "b")}
        client = await self.window("watch-scorecard", groups)
        entered, release = asyncio.Event(), asyncio.Event()

        async def slow_start(*args):
            entered.set()
            await release.wait()

        with patch.object(WatchScorecard, "start", side_effect=slow_start):
            opening = asyncio.create_task(self.api(client, "/start?set=a", {"captures": list(groups["a"]), "budget": 1}))
            try:
                await asyncio.wait_for(entered.wait(), 5)
                await self.api(client, "?set=a", status=429)
                self.assertEqual((await self.api(client, "?set=b"))["stage"], "setup")
            finally:
                release.set()
                await opening

    async def test_rejects_missing_mixed_or_duplicate_captures(self):
        a = await self.captures("ES", "a")
        b = await self.captures("NQ", "b")
        for right in ({}, a, {**b, **a}, dict([next(iter(b.items()))])):
            with self.assertRaises(ReceiptError), patch("gex_terminal.wind_tunnel_cli.serve_window") as launch:
                await run(parser().parse_args(["serve", "--watch-scorecard", *self.flags({"a": a, "b": right})]))
            launch.assert_not_awaited()

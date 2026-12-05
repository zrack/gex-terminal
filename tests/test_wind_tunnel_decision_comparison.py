"""Compare two blinded decision briefs and restore their verified outcomes atomically."""

import asyncio
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from aiohttp import ClientSession

from gex_terminal.wind_tunnel_decision_brief import DecisionBrief
from gex_terminal.wind_tunnel_decision_comparison import OPERATION
from gex_terminal import wind_tunnel_decision_session_comparison as session_pair
from gex_terminal.wind_tunnel_saved_replay import SavedReplay
from gex_terminal.wind_tunnel_server import ReceiptStore, assemble_receipt, start_server
from tests.test_wind_tunnel_blind_review import reproduce_with_captures
from tests.test_wind_tunnel_decision_brief import events
from tests.test_wind_tunnel_saved_investigation import saved_spot_flip_events, write_saved_flip_fixture


BASE = "/api/decision-brief"
PAIR = BASE + "/comparison"


class DecisionComparisonTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = self.root / "receipts"
        self.paths = {}
        for symbol, prices in (("ES", [(90, 5000.25)]), ("NQ", [(90, 20010)])):
            path, _ = await write_saved_flip_fixture(self.root, events(prices, symbol=symbol), symbol=symbol)
            self.paths[symbol] = path

    async def window(self, paths=None, *, symbol=None):
        briefs = {s: DecisionBrief(SavedReplay(p, symbol=symbol or s)) for s, p in (paths or self.paths).items()}
        runner, url = await start_server(self.store, port=0, decision_briefs=briefs)
        self.addAsyncCleanup(runner.cleanup)
        origin, capability = url.split("/#cap=")
        client = ClientSession(base_url=origin, headers={"X-GEX-Capability": capability})
        self.addAsyncCleanup(client.close)
        return client

    async def post(self, client, path, body, status=200):
        async with client.post(path, json=body) as response:
            result = await response.json()
            self.assertEqual(response.status, status, result)
            return result

    async def get(self, client, path, status=200):
        async with client.get(path) as response:
            result = await response.json()
            self.assertEqual(response.status, status, result)
            return result

    async def commit(self, client, market, attention, forecast):
        return await self.post(client, BASE + "/commit?symbol=" + market,
                               {"attention": attention, "forecast": forecast})

    async def saved_pair(self, client):
        await self.commit(client, "ES", "watch", "tests")
        await self.commit(client, "NQ", "pass", "no_test")
        return (await self.post(client, PAIR + "/save", {"name": "Paired read"}))["id"]

    async def test_contributions_use_only_the_selected_capture_and_flip(self):
        self.paths["ES"], checksum = await write_saved_flip_fixture(self.root, saved_spot_flip_events())
        client = await self.window()
        url = BASE + "/contributions"
        await self.get(client, url, 400)
        report = await self.get(client, url + "?symbol=ES")
        self.assertEqual((report["symbol"], report["sequence"], report["capture_sha256"]), ("ES", 3, checksum))
        self.assertEqual(set(report), {"symbol", "sequence", "capture_sha256", "contributions", "net_gex_delta"})
        rows = report["contributions"]
        self.assertEqual({(r["strike"], r["option_type"]) for r in rows}, {(5000, "P"), (5100, "C")})
        self.assertAlmostEqual(sum(r["delta_gex"] for r in rows), report["net_gex_delta"])
        nq = await self.get(client, url + "?symbol=NQ")
        self.assertNotEqual(nq["capture_sha256"], checksum)
        self.assertEqual({r["strike"] for r in nq["contributions"]}, {20000})
        for market in self.paths:
            self.assertEqual((await self.get(client, BASE + "?symbol=" + market))["stage"], "blind")
        self.assertEqual(await self.get(client, url + "?symbol=ES"), report)

    async def test_reveals_are_independent_and_a_single_receipt_round_trips(self):
        client = await self.window()
        for s, level in (("ES", 5000), ("NQ", 20000)):
            state = await self.get(client, BASE + "?symbol=" + s)
            self.assertEqual(state["brief"]["level"], level)
            self.assertEqual(state["brief"]["without_update"]["net_sign"], -1)
            self.assertNotIn("outcome", state)
        await self.post(client, PAIR + "/save", {"name": "early"}, 400)
        es = await self.commit(client, "ES", "watch", "tests")
        self.assertTrue(es["outcome"]["correct"])
        await self.post(client, PAIR + "/save", {"name": "early"}, 400)
        self.assertNotIn("outcome", await self.get(client, BASE + "?symbol=NQ"))
        nq = await self.commit(client, "NQ", "pass", "no_test")
        self.assertIsNone(nq["outcome"]["correct"])
        async def save_or_retry():
            body = {"name": "ES hit"}
            async with client.post(PAIR + "/save", json=body) as response:
                if response.status != 429:
                    self.assertEqual(response.status, 200)
                    return await response.json()
            return await self.post(client, PAIR + "/save", body)

        first, second = await asyncio.gather(save_or_retry(), save_or_retry())
        receipt_id = first["id"]
        self.assertEqual(first, second)
        export = PAIR + f"/receipts/{receipt_id}/export"
        receipt = await self.get(client, export)
        self.assertEqual(receipt["kind"], OPERATION)
        self.assertEqual(len(list(self.store.glob("*.json"))), 2)  # Receipt and workspace ownership marker.
        for s, expected in (("es", es), ("nq", nq)):
            child = receipt["result"][s]
            self.assertEqual(child["commit"], expected["commit"])
            self.assertEqual(child["brief"], expected["brief"])
            self.assertEqual(child["outcome"], expected["outcome"])
            self.assertEqual(child["request"], receipt["request"][s])
        fresh = await self.window()
        for s in self.paths:
            await self.get(fresh, BASE + "?symbol=" + s)
        self.assertNotIn("name", (await self.get(fresh, PAIR))["receipts"][0])
        await self.get(fresh, export, 400)
        restored = await self.post(fresh, PAIR + "/reopen", {"id": receipt_id})
        self.assertEqual(restored, {"id": receipt_id, "briefs": {"ES": es, "NQ": nq}})
        self.assertEqual(await self.get(fresh, export), receipt)
        self.assertEqual(await self.post(fresh, PAIR + "/save", {"name": "retry"}), {"id": receipt_id})
        artifact = self.root / "comparison.json"
        artifact.write_text(json.dumps(receipt))
        checked = await reproduce_with_captures(artifact, list(reversed(list(self.paths.items()))))
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertEqual(json.loads(checked.stdout)["result"], receipt["result"])
        missing = await reproduce_with_captures(artifact, [("NQ", self.paths["NQ"])])
        self.assertNotEqual(missing.returncode, 0)

    async def test_failed_reproduction_or_different_capture_cannot_reveal_either_side(self):
        client = await self.window()
        receipt_id = await self.saved_pair(client)
        with closing(ReceiptStore(self.store)) as store:
            forged = deepcopy(store.load(receipt_id)["result"])
            forged["nq"]["outcome"]["observations"] += 1
            altered = store.save(assemble_receipt("Modified", OPERATION, forged))
        fresh = await self.window()
        await self.post(fresh, PAIR + "/reopen", {"id": altered["receipt_sha256"]}, 400)
        for s in self.paths:
            state = await self.get(fresh, BASE + "?symbol=" + s)
            self.assertIsNone(state["commit"])
            self.assertNotIn("outcome", state)
        other_dir = self.root / "other"
        other_dir.mkdir()
        other, _ = await write_saved_flip_fixture(other_dir, events([(10, 20005)], symbol="NQ"), symbol="NQ")
        wrong = await self.window({**self.paths, "NQ": other})
        await self.post(wrong, PAIR + "/reopen", {"id": receipt_id}, 400)
        self.assertEqual((await self.get(wrong, PAIR))["receipts"], [])
        self.assertNotIn("outcome", await self.get(wrong, BASE + "?symbol=ES"))
        await self.commit(fresh, "NQ", "watch", "tests")
        await self.post(fresh, PAIR + "/reopen", {"id": receipt_id}, 400)
        self.assertNotIn("outcome", await self.get(fresh, BASE + "?symbol=ES"))

    async def test_pair_reopen_preserves_child_receipt_and_rejects_single_capture(self):
        client = await self.window()
        receipt_id = await self.saved_pair(client)
        solo = await self.post(client, BASE + "/save?symbol=ES", {"name": "ES only"})
        fresh = await self.window()
        await self.post(fresh, BASE + "/reopen?symbol=ES", solo)
        restored = await self.post(fresh, PAIR + "/reopen", {"id": receipt_id})
        self.assertEqual(restored["briefs"]["ES"]["receipt_sha256"], solo["id"])
        self.assertIsNone(restored["briefs"]["NQ"]["receipt_sha256"])
        await self.post(fresh, PAIR + "/reopen", solo, 400)
        await self.post(fresh, BASE + "/reopen?symbol=ES", {"id": receipt_id}, 400)
        single = await self.window({"ES": self.paths["ES"]})
        await self.get(single, PAIR, 400)
        await self.post(single, PAIR + "/reopen", {"id": receipt_id}, 400)

    async def exercise_same_market(self, symbol):
        # Same market, basename, level and flip sequence. Only the capture identifies the decision.
        level = 5000 if symbol == "ES" else 20000
        right_dir = self.root / symbol
        right_dir.mkdir()
        right, _ = await write_saved_flip_fixture(
            right_dir, events([(s, level + 10) for s in range(300, 1801, 300)], symbol=symbol), symbol=symbol)
        left, _ = await write_saved_flip_fixture(self.root, events([(90, level)], symbol=symbol), symbol=symbol)
        paths = {"left": left, "right": right}
        client = await self.window(paths, symbol=symbol)
        for query in ("", "?symbol=" + symbol, "?session=" + symbol, "?session=left&session=right"):
            await self.get(client, BASE + query, 400)
        for side in paths:
            state = await self.get(client, BASE + "?session=" + side)
            self.assertEqual(state["brief"]["level"], level)
            self.assertEqual(state["brief"]["without_update"]["net_sign"], -1)
            self.assertEqual(set(state), {"brief", "stage", "commit"})
            self.assertEqual(state["stage"], "blind")

        # Commit the right panel first. Its call and outcome cannot unlock the left panel.
        right_state = await self.post(client, BASE + "/commit?session=right", {"attention": "pass", "forecast": "no_test"})
        self.assertEqual(right_state["outcome"]["actual"], "no_test")
        await self.post(client, BASE + "/commit?session=left", {"attention": "watch"}, 400)
        self.assertNotIn("outcome", await self.get(client, BASE + "?session=left"))
        await self.post(client, PAIR + "/save", {"name": "early"}, 400)
        left_state = await self.post(client, BASE + "/commit?session=left", {"attention": "watch", "forecast": "tests"})
        self.assertEqual(left_state["outcome"]["actual"], "tests")
        saved = await self.post(client, PAIR + "/save", {"name": "Opposite outcomes"})
        export = PAIR + "/receipts/" + saved["id"] + "/export"
        receipt = await self.get(client, export)
        self.assertEqual(receipt["kind"], session_pair.OPERATION)
        self.assertEqual(receipt["request"]["symbol"], symbol)
        self.assertEqual(len(list(self.store.glob("[!.]*.json"))), 1)
        self.assertNotIn(str(self.root), json.dumps(receipt))
        for side, state in (("left", left_state), ("right", right_state)):
            for key in ("brief", "commit", "outcome"):
                self.assertEqual(receipt["result"][side][key], state[key])
            self.assertEqual(receipt["request"][side]["capture_sha256"], state["brief"]["capture_sha256"])
        swapped = await self.window({"left": right, "right": left}, symbol=symbol)
        for side in paths:
            self.assertNotIn("outcome", await self.get(swapped, BASE + "?session=" + side))
        self.assertNotIn("name", (await self.get(swapped, PAIR))["receipts"][0])
        await self.get(swapped, export, 400)
        with closing(ReceiptStore(self.store)) as store:
            altered = deepcopy(receipt["result"])
            altered["right"]["outcome"]["actual"] = "tests"
            bad = store.save(assemble_receipt("Altered", session_pair.OPERATION, altered))
        await self.post(swapped, PAIR + "/reopen", {"id": bad["receipt_sha256"]}, 400)
        for side in paths:
            self.assertNotIn("outcome", await self.get(swapped, BASE + "?session=" + side))
        restored = await self.post(swapped, PAIR + "/reopen", saved)
        self.assertEqual(restored["briefs"], {"left": right_state, "right": left_state})
        for original, current in (("left", "right"), ("right", "left")):
            rebuilt = await self.get(swapped, BASE + "/contributions?session=" + current)
            self.assertEqual(rebuilt, await self.get(client, BASE + "/contributions?session=" + original))
        self.assertEqual(await self.get(swapped, export), receipt)
        self.assertEqual(await self.post(swapped, PAIR + "/save", {"name": "retry"}), saved)

        artifact = self.root / "export.json"
        artifact.write_text(json.dumps(receipt))
        checked = await reproduce_with_captures(artifact, [(symbol, right), (symbol, left)])
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertEqual(json.loads(checked.stdout)["result"], receipt["result"])
        wrong = await reproduce_with_captures(artifact, [(symbol, left), (symbol, left)])
        self.assertNotEqual(wrong.returncode, 0)
        self.assertIn("checksum", wrong.stderr)

        third_dir = self.root / "third"
        third_dir.mkdir()
        third, _ = await write_saved_flip_fixture(third_dir, events([(120, level + 2)], symbol=symbol), symbol=symbol)
        unrelated = await self.window({"left": left, "right": third}, symbol=symbol)
        await self.post(unrelated, PAIR + "/reopen", saved, 400)
        self.assertEqual((await self.get(unrelated, PAIR))["receipts"], [])
        self.assertNotIn("outcome", await self.get(unrelated, BASE + "?session=left"))

    async def test_two_saved_es_sessions(self):
        await self.exercise_same_market("ES")

    async def test_two_saved_nq_sessions(self):
        await self.exercise_same_market("NQ")

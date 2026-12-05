"""Two independent commitments at identical cutoffs; one reproducible market-bound receipt."""

from contextlib import AsyncExitStack
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from aiohttp import ClientSession

from gex_terminal import wind_tunnel_two_pass as staged
from gex_terminal.wind_tunnel_server import start_server
from tests.test_wind_tunnel_decision_brief import events
from tests.test_wind_tunnel_blind_review import reproduce_with_captures
from tests.test_wind_tunnel_saved_investigation import write_saved_flip_fixture


class TwoPassTests(unittest.IsolatedAsyncioTestCase):
    symbol = "ES"
    wall = 5000

    async def asyncSetUp(self):
        self.stack = await self.enterAsyncContext(AsyncExitStack())
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.paths = {}
        cases = ([(100, self.wall)], [(t, self.wall + 5) for t in range(300, 1801, 300)],
                 [(60, self.wall + 10)], [(200, self.wall)])
        for index,prices in enumerate(cases):
            directory = self.root / str(index)
            directory.mkdir()
            data = events(prices, symbol=self.symbol)
            data[0]["price"] += index
            path, key = await write_saved_flip_fixture(directory, data, symbol=self.symbol)
            self.paths[key] = path
        self.keys = list(self.paths)
        self.study = self.new_study()

    def new_study(self):
        study = staged.TwoPassScorecard(self.paths, symbol=self.symbol)
        self.stack.callback(study.close)
        return study

    def calls(self, watches, forecast="tests"):
        return {key: {"attention": "watch" if i in watches else "pass", "forecast": forecast}
                for i, key in enumerate(self.keys)}

    async def window(self):
        runner, url = await start_server(self.root/"saved", port=0, watch_scorecard=self.new_study())
        self.stack.push_async_callback(runner.cleanup)
        u = urlsplit(url)
        return await self.stack.enter_async_context(ClientSession(base_url=f"{u.scheme}://{u.netloc}",
                                         headers={"X-GEX-Capability": u.fragment.removeprefix("cap=")}))

    async def test_two_http_gates_swap_and_fresh_process_reproduction(self):
        api = "/api/watch-scorecard"
        client = await self.window()
        async def post(route, body, status=200, window=None):
            async with (window or client).post(api + route, json=body) as response:
                content = await response.json()
                self.assertEqual(response.status, status, content)
                return content

        first, second = self.calls({1}), self.calls({0}, "no_test")
        pairs = {self.keys[0]:self.keys[1]}
        with patch.object(staged.decision, "observe_prices", side_effect=AssertionError("premature outcome")):
            s = await post("/start", {"captures":self.keys,"budget":1})
            self.assertEqual(s["symbol"], self.symbol)
            self.assertEqual(s["stage"],"distance")
            for case in s["cases"].values():
                self.assertEqual(set(case), {"brief"})
                self.assertEqual(set(case["brief"]), set(staged.DISTANCE_FIELDS))
            sid = s["study_id"]
            await post("/submit", {"study_id":sid,"calls":first,"pairs":{},"first_sha256":"invented"},400)
            await post("/first-read", {"study_id":sid,"calls":self.calls({})},400)
            s = await post("/first-read", {"study_id":sid,"calls":first})
            self.assertEqual(s["stage"],"evidence")
            self.assertIsNone(s["result"])
            self.assertNotIn("outcome",json.dumps(s))
            self.assertTrue(all(c["contributions"] for c in s["cases"].values()))
            frozen = s["first_read"]
            self.assertEqual((await post("/first-read",{"study_id":sid,"calls":first}))["first_read"],frozen)
            await post("/first-read",{"study_id":sid,"calls":second},400)
            await post("/save",{"name":"Too early"},400)
            payload = {"study_id":sid,"calls":second,"pairs":pairs,"first_sha256":s["first_sha256"]}
            await post("/submit",{**payload,"pairs":{}},400)
            await post("/submit",{**payload,"calls":self.calls({0,1})},400)

        s = await post("/submit",payload)
        result = s["result"]
        self.assertEqual(result["request"]["first_read"],frozen)
        self.assertEqual(result["net_tests_gained"],1)
        self.assertEqual(result["swaps"],[{"added":self.keys[0],"dropped":self.keys[1],"delta":1}])
        self.assertEqual((result["distance_read"]["caught"],result["operator"]["caught"]),(0,1))
        self.assertEqual((result["first_forecast_correct"],result["forecast_correct"],result["forecast_scored"]),(2,1,3))
        self.assertEqual((await post("/submit",payload))["result"],result)
        await post("/submit",{**payload,"calls":first,"pairs":{}},400)
        saved = await post("/save",{"name":"One gained test"})
        rid = saved["receipt_id"]
        async with client.get(api+"/receipts/"+rid+"/export") as resp:
            self.assertEqual(resp.status,200)
            self.assertIn(f'filename="{self.symbol.lower()}-two-pass-scorecard-', resp.headers["Content-Disposition"])
            artifact = self.root/"two-pass.json"
            artifact.write_bytes(await resp.read())
        fresh = await self.window()
        reopened = await post("/reopen",{"id":rid},window=fresh)
        self.assertEqual(reopened["result"],result)
        self.assertEqual(reopened["first_read"],frozen)
        blind = await self.window()
        await post("/start",{"captures":self.keys,"budget":1},window=blind)
        await post("/reopen",{"id":rid},400,window=blind)
        async with blind.get(api+"/receipts/"+rid+"/export") as resp:
            self.assertEqual(resp.status,400)
        inputs = [(self.symbol,p) for p in reversed(self.paths.values())]
        check = await reproduce_with_captures(artifact,inputs)
        self.assertEqual(check.returncode,0,check.stderr)
        proof = json.loads(check.stdout)
        self.assertEqual((proof["status"],proof["expected_result_sha256"]),("verified",proof["actual_result_sha256"]))
        self.assertNotEqual((await reproduce_with_captures(artifact,inputs[:-1])).returncode,0)
        other = "NQ" if self.symbol == "ES" else "ES"
        self.assertNotEqual((await reproduce_with_captures(artifact, [(other, p) for _, p in inputs])).returncode, 0)

    async def test_paired_coverage_survives_an_interrupted_second_read(self):
        study = self.study
        await study.start(self.keys,2)
        sid = study.study_id
        study.lock_first(sid,self.calls({0,1}))
        first_hash = study.status()["first_sha256"]
        a,b,c,d = self.keys
        final = self.calls({2,3})
        with self.assertRaises(ValueError):
            await study.submit(sid,final,first_sha256=first_hash,pairs={c:a,d:a})
        pairs = {c:a,d:b}
        with patch.object(staged.decision,"observe_prices",side_effect=ValueError("interrupted")):
            with self.assertRaisesRegex(ValueError,"interrupted"):
                await study.submit(sid,final,first_sha256=first_hash,pairs=pairs)
        self.assertEqual(study.status()["stage"],"committed")
        self.assertIsNone(study.result)
        with self.assertRaisesRegex(ValueError,"already been committed"):
            await study.submit(sid,final,first_sha256=first_hash,pairs={c:b,d:a})
        result = await study.submit(sid,final,first_sha256=first_hash,pairs=pairs)
        self.assertEqual({r["added"]:r["delta"] for r in result["swaps"]},{c:None,d:1})
        self.assertEqual(result["operator"]["selected_unscored"],1)
        self.assertIsNone(result["net_tests_gained"])

    async def test_kept_watches_with_revised_forecast_and_negative_swap(self):
        for idx, (first,final) in enumerate((({0},{0}),({0},{1}),({0},{3}))):
            study = self.new_study()
            await study.start(self.keys,1)
            study.lock_first(study.study_id,self.calls(first))
            pairs = {} if idx == 0 else {self.keys[next(iter(final))]:self.keys[0]}
            result = await study.submit(study.study_id,self.calls(final,"no_test"),
                                        first_sha256=study.status()["first_sha256"],pairs=pairs)
            self.assertEqual([s["delta"] for s in result["swaps"]],([],[-1],[0])[idx])
            self.assertEqual(result["net_tests_gained"],(0,-1,0)[idx])


class NQTwoPassTests(TwoPassTests):
    symbol = "NQ"
    wall = 20000

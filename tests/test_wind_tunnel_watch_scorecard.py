"""Saved ES watch allocation, blind scoring, receipt binding and loopback workflow."""

from contextlib import AsyncExitStack
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from aiohttp import ClientSession

from gex_terminal import wind_tunnel_watch_scorecard as watch
from gex_terminal.wind_tunnel_server import start_server
from tests.test_wind_tunnel_decision_brief import events
from tests.test_wind_tunnel_blind_review import reproduce_with_captures
from tests.test_wind_tunnel_saved_investigation import write_saved_flip_fixture


class WatchScorecardTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.stack = await self.enterAsyncContext(AsyncExitStack())
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.paths = {}
        self.keys = []
        for i, prices in enumerate(([(100, 5000)], [(t, 5005) for t in range(300, 1801, 300)], [(60, 5010)])):
            data = events(prices)
            data[0]["price"] += i * 2
            directory = self.root / str(i)
            directory.mkdir()
            path, key = await write_saved_flip_fixture(directory, data)
            self.paths[key] = path
            self.keys.append(key)
        self.calls = {k: {"attention": "watch" if i == 1 else "pass", "forecast": "no_test" if i == 1 else "tests"}
                      for i, k in enumerate(self.keys)}
        self.study = watch.WatchScorecard(self.paths)
        self.stack.callback(self.study.close)

    async def window(self, study):
        runner, url = await start_server(self.root / "workspace", port=0, watch_scorecard=study)
        self.stack.push_async_callback(runner.cleanup)
        u = urlsplit(url)
        return await self.stack.enter_async_context(ClientSession(base_url=f"{u.scheme}://{u.netloc}",
                                     headers={"X-GEX-Capability": u.fragment.removeprefix("cap=")}))

    async def test_complete_gate_distance_baseline_unknowns_and_receipt(self):
        api = "/api/watch-scorecard"
        client = await self.window(self.study)

        async def post(endpoint, body, expected=200, *, window=None):
            async with (window or client).post(api + endpoint, json=body) as resp:
                text = await resp.text()
                self.assertEqual(resp.status, expected, text)
                return json.loads(text)

        with patch.object(watch.decision, "observe_prices", side_effect=AssertionError("early access")):
            await post("/start", {"captures": self.keys, "budget": True}, 400)
            await post("/start", {"captures": [self.keys[0]]*2, "budget": 1}, 400)
            state = await post("/start", {"captures": self.keys, "budget": 1})
            self.assertEqual(state["stage"], "blind")
            self.assertNotIn("outcome", json.dumps(state))
            for key, case in state["cases"].items():
                self.assertEqual(key, case["brief"]["capture_sha256"])
                self.assertTrue(case["contributions"])
            sid = state["study_id"]
            await post("/save", {"name":"Premature"}, 400)
            await post("/submit", {"study_id": sid, "calls": {}}, 400)
            await post("/submit", {"study_id": "other", "calls": self.calls}, 400)
            await post("/submit", {"study_id": sid, "calls": {k:{**v,"attention":"pass"} for k,v in self.calls.items()}}, 400)
            self.assertIsNone(self.study.request)
        state = await post("/submit", {"study_id":sid, "calls":self.calls})
        res = state["result"]
        self.assertEqual((res["operator"]["caught"],res["operator"]["passed_tests"],res["closest"]["caught"]), (0,1,1))
        self.assertTrue(res["cases"][self.keys[0]]["closest_wall"])
        self.assertEqual((res["forecast_correct"],res["forecast_scored"],res["unscored"]), (2,2,1))
        self.assertEqual(res["operator"]["passed_unscored"],1)
        self.assertEqual(res["cases"][self.keys[0]]["outcome"]["first_test"]["price"],5000)
        await post("/submit", {"study_id":sid, "calls":{**self.calls,self.keys[0]:{"attention":"pass","forecast":"no_test"}}},400)
        state = await post("/save", {"name":"A title containing a result"})
        rid = state["receipt_id"]
        self.assertEqual((await post("/save", {"name":"Repeat"}))["receipt_id"],rid)
        async with client.get(api+"/receipts/"+rid+"/export") as response:
            self.assertEqual(response.status,200)
            artifact = self.root/"export.json"
            artifact.write_bytes(await response.read())
        fresh = watch.WatchScorecard(dict(reversed(list(self.paths.items()))))
        self.stack.callback(fresh.close)
        other = await self.window(fresh)
        async with other.get(api) as response:
            self.assertNotIn("A title containing a result",await response.text())
        async with other.get(api+"/receipts/"+rid+"/export") as response:
            self.assertEqual(response.status,400)
        restored = await post("/reopen",{"id":rid},window=other)
        self.assertEqual(restored["result"],res)
        inputs = [("ES",self.paths[k]) for k in reversed(self.keys)]
        check = await reproduce_with_captures(artifact,inputs)
        self.assertEqual(check.returncode,0,check.stderr)
        self.assertEqual(json.loads(check.stdout)["status"],"verified")
        self.assertNotEqual((await reproduce_with_captures(artifact,inputs[:-1])).returncode,0)

    async def test_failed_calculation_locks_all_calls_and_retry_is_exact(self):
        await self.study.start(self.keys[:2],1)
        calls = {k:self.calls[k] for k in self.keys[:2]}
        with patch.object(watch.decision,"observe_prices",side_effect=ValueError("interrupted")):
            with self.assertRaisesRegex(ValueError,"interrupted"):
                await self.study.submit(self.study.study_id,calls)
        self.assertEqual(self.study.status()["stage"],"committed")
        self.assertIsNone(self.study.result)
        with self.assertRaisesRegex(ValueError,"already been committed"):
            await self.study.submit(self.study.study_id,{k:{**v,"forecast":"tests"} for k,v in calls.items()})
        result = await self.study.submit(self.study.study_id,calls)
        self.assertEqual(await self.study.submit(self.study.study_id,calls),result)

    async def test_distance_tie_and_unscored_selected_wall_keep_fixed_budget(self):
        # Equal absolute distances on opposite sides; tie order must ignore the operator and outcomes.
        await self.study.start(self.keys,1)
        for i,key in enumerate(sorted(self.paths)):
            self.study.cases[key]["brief"]["distance_ticks"] = -2 if i == 0 else 2
        calls = {k:{**v,"attention": "watch" if k==self.keys[2] else "pass"} for k,v in self.calls.items()}
        res = await self.study.submit(self.study.study_id,calls)
        self.assertEqual([k for k,row in res["cases"].items() if row["closest_wall"]],[min(self.paths)])
        self.assertEqual(res["operator"]["selected_unscored"],1)

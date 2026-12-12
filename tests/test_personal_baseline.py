import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, AsyncMock, Mock

from aiohttp.test_utils import make_mocked_request

from gex_terminal.personal_baseline import Baselines, ReceiptError, digest, verify_record
from gex_terminal.workspace_history import History
from gex_terminal.wind_tunnel_workspace import create_workspace_app, TOKEN_KEY


class PersonalTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.history = History(self.path)
        self.addCleanup(self.history.close)
        self.api = Baselines(self.history, {})
        self.addCleanup(self.api.close)
        self.inputs = {"capture": None, "cutoff": ""}
        self.start = await self.api.start(self.inputs)
        self.key = self.start["id"]
        self.first = {"id": self.key, "price": 5000, "rationale": "Opening range"}
        self.final = {**self.first, "price": 5010, "rationale": "Try a different level"}

    async def test_independent_commitments_retry_resume_and_exact_replay(self):
        self.assertEqual(set(self.start), {"chart", "stage", "id"})
        self.assertTrue(self.start["chart"]["synthetic"])
        self.assertFalse("wall" in json.dumps(self.start).lower())
        with self.assertRaises(ReceiptError):
            await self.api.submit("final", self.final)
        with patch("gex_terminal.personal_baseline.secrets.choice", return_value="gamma"):
            second = await self.api.submit("first", self.first)
        self.assertTrue(second["evidence"]["levels"])
        self.assertNotIn("outcome", second)
        with self.assertRaises(ReceiptError):
            await self.api.submit("first", self.final)
        self.api.close()
        again = Baselines(self.history, {})
        self.addCleanup(again.close)
        self.assertEqual(await again.start(self.inputs), second)
        result = await again.submit("final", self.final)
        self.assertEqual(result["outcome"]["delta"], -1)
        self.assertEqual(await again.start(self.inputs), result)
        self.assertEqual(await again.submit("final", self.final), result)
        with self.assertRaises(ReceiptError):
            await again.submit("final", self.first)
        result.pop("stage")
        self.assertEqual((await verify_record(result))["status"], "verified")
        result["outcome"]["delta"] = 1
        result.pop("sha256")
        result["sha256"] = digest(result)
        with self.assertRaisesRegex(ReceiptError, "differs"):
            await verify_record(result)

    async def test_control_and_malformed_choices(self):
        for price in [0, None, True, 5000.1, 1000001, "5000"]:
            with self.assertRaises(ReceiptError):
                await self.api.submit("first", {**self.first, "price": price})
        for reason in ["", "a\nb", "a" * 241]:
            with self.assertRaises(ReceiptError):
                await self.api.submit("first", {**self.first, "rationale": reason})
        with patch("gex_terminal.personal_baseline.secrets.choice", return_value="chart"):
            second = await self.api.submit("first", self.first)
        self.assertNotIn("evidence", second)
        result = await self.api.submit("final", self.first)
        self.assertNotIn("evidence", result)
        self.assertEqual(result["outcome"]["delta"], 0)

    async def test_capacity_checked_at_each_write(self):
        with patch("gex_terminal.decision_ledger.MAX_DECISIONS", 0), self.assertRaises(ReceiptError):
            await self.api.submit("first", self.first)
        self.assertFalse(list(self.path.glob("first-*")))
        await self.api.submit("first", self.first)
        with patch("gex_terminal.decision_ledger.MAX_BYTES", 0), self.assertRaises(ReceiptError):
            await self.api.submit("final", self.final)
        self.assertFalse(list(self.path.glob("final-*")))
        self.assertEqual((await self.api.submit("final", self.final))["stage"], "revealed")

    async def test_incompatible_pending_does_not_consume_open_slot(self):
        await self.api.submit("first", self.first)
        self.api.close()
        fresh = Baselines(self.history, {})
        self.addCleanup(fresh.close)
        with patch("gex_terminal.personal_baseline.identity", return_value={"version": "other"}):
            with self.assertRaisesRegex(ReceiptError, "original build"):
                await fresh.start(self.inputs)
        self.assertEqual(fresh.open, {})
        self.assertEqual((await fresh.start(self.inputs))["stage"], "second")

    async def test_corrupt_lock_fails_closed(self):
        await self.api.submit("first", self.first)
        lock = self.path / f"first-{self.key}.json"
        lock.write_text(lock.read_text().replace("Opening range", "Updated"))
        with self.assertRaises(ReceiptError):
            await self.api.submit("final", self.final)

    async def test_http_capability_download_gating_and_restart(self):
        app = create_workspace_app(self.path, {}, origin="http://127.0.0.1:8877")
        app.freeze()
        self.addAsyncCleanup(app.cleanup)

        async def request(action, data=None, token=True):
            headers = {"Host": "127.0.0.1:8877", "Content-Type": "application/json"}
            if token:
                headers["X-GEX-Capability"] = app[TOKEN_KEY]
            req = make_mocked_request("POST" if data else "GET", "/api/baseline/" + action,
                                      headers=headers, app=app,
                                      payload=Mock(readany=AsyncMock(side_effect=[json.dumps(data).encode(), b""])))
            return await app._handle(req)

        self.assertEqual((await request("start", self.inputs, False)).status, 403)
        self.assertEqual((await request("start", {**self.inputs, "capture": "/tmp/other"})).status, 400)
        self.assertEqual((await request("start", self.inputs)).status, 200)
        self.assertEqual((await request("first", self.first)).status, 200)
        name = "receipt/" + self.key
        self.assertEqual((await request(name)).status, 404)
        self.assertEqual((await request("final", self.final)).status, 200)
        self.assertEqual((await request(name, token=False)).status, 403)
        receipt = json.loads((await request(name)).body)
        self.assertEqual((await verify_record(receipt))["status"], "verified")

    async def test_restart_finishes_interrupted_scoring_with_original_choices(self):
        await self.api.submit("first", self.first)
        with patch("gex_terminal.personal_baseline.evaluate_pair", side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                await self.api.submit("final", self.final)
        self.api.close()
        fresh = Baselines(self.history, {})
        self.addCleanup(fresh.close)
        result = await fresh.start(self.inputs)
        self.assertEqual(result["stage"], "revealed")
        self.assertEqual(result["final"]["price"], self.final["price"])
        self.assertEqual(result["final"]["rationale"], self.final["rationale"])

    async def test_rehashed_invalid_lock_is_not_a_valid_record(self):
        await self.api.submit("first", self.first)
        receipt = await self.api.submit("final", self.final)
        receipt.pop("stage")
        receipt.pop("sha256")
        receipt["final"]["locked_at"] = "1990-01-01T00:00:00Z"
        receipt["sha256"] = digest(receipt)
        with self.assertRaises(ReceiptError):
            await verify_record(receipt)

"""Exercise the workspace dispatch boundary locally and with real loopback on CI."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock, patch
from urllib.parse import urlsplit

from aiohttp import ClientSession
from aiohttp.test_utils import make_mocked_request

from gex_terminal import wind_tunnel_workspace as hub
from tests.test_wind_tunnel_saved_investigation import write_saved_flip_fixture


class WorkspaceTests(unittest.IsolatedAsyncioTestCase):
    origin = "http://127.0.0.1:8901"

    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.es, self.key = await write_saved_flip_fixture(self.root)
        self.nq, self.key2 = await write_saved_flip_fixture(self.root, symbol="NQ")
        catalog = hub.register_captures([("ES", self.es), ("NQ", self.nq)])
        self.app = hub.create_workspace_app(self.root / "local", catalog, origin=self.origin)
        self.app.freeze()
        self.addAsyncCleanup(self.app.cleanup)

    async def request(self, path, body=None, **headers):
        default = {"Host": urlsplit(self.origin).netloc, "X-GEX-Capability": self.app[hub.TOKEN_KEY],
                   "Content-Type": "application/json"}
        payload = Mock(readany=AsyncMock(side_effect=[json.dumps(body).encode(), b""]))
        req = make_mocked_request("GET" if body is None else "POST", path, headers={**default, **headers},
                                  payload=payload, app=self.app)
        return await self.app._handle(req)

    async def test_boundary_and_catalog(self):
        for headers in ({"Origin": "https://example.test"}, {"Host": "other"},
                        {"X-GEX-Capability": "bad"}):
            self.assertEqual((await self.request("/api/workspace", **headers)).status, 403)
        response = await self.request("/api/workspace")
        self.assertEqual(response.status, 200)
        self.assertNotIn(str(self.root), response.text)
        self.assertEqual(json.loads(response.text)["captures"][0],
                         {"id": self.key, "symbol": "ES", "name": self.es.name})
        self.assertEqual((await self.request("/static/workspace.js")).status, 200)
        self.assertEqual((await self.request("/static/not-registered.js")).status, 404)
        selection = {"mode": "level-watchlist", "captures": [self.key]}
        self.assertEqual((await self.request("/api/preferences", selection)).status, 200)
        self.assertEqual(json.loads((await self.request("/api/workspace")).text)["preferences"], selection)

    async def test_allowlist_changed_capture_and_cardinality(self):
        for captures in ([("NQ", self.es)], [("ES", self.es)] * 2):
            with self.assertRaises(hub.ReceiptError):
                hub.register_captures(captures)
        with patch.object(hub.cli, "start_server") as start:
            for mode, ids in (("explore", [str(self.es)]), ("../other", []),
                              ("blind-study", [self.key, self.key2]), ("blind-review", []),
                              ("decision-brief", [self.key, self.key]), ("level-watchlist", []),
                              ("watch-scorecard", [self.key]), ("two-pass-scorecard", [self.key, self.key2])):
                response = await self.request("/api/launch", {"mode": mode, "captures": ids})
                self.assertEqual(response.status, 400)
            self.es.write_bytes(b"changed")
            response = await self.request("/api/launch", {"mode": "blind-review", "captures": [self.key]})
            self.assertEqual(response.status, 400)
            self.assertIn("changed", response.text)
            start.assert_not_called()

    async def test_child_reuse_and_cleanup(self):
        runner = AsyncMock()
        url = "http://127.0.0.1:4567/#cap=temporary"
        body = {"mode": "blind-review", "captures": [self.key]}
        with patch.object(hub.cli, "start_server", return_value=(runner, url)) as start:
            for _ in range(2):
                response = await self.request("/api/launch", body)
                self.assertEqual(json.loads(response.text), {"url": url})
            self.assertEqual(start.await_count, 1)
            self.assertEqual(start.await_args.kwargs["port"], 0)
            self.assertEqual(start.await_args.kwargs["blind_reviews"]["ES"].replay.path, self.es)
            self.assertNotIn("temporary", (await self.request("/api/workspace")).text)
            self.assertEqual((await self.request("/api/close", {})).status, 200)
            runner.cleanup.assert_awaited_once()
            await self.request("/api/launch", body)
            self.assertEqual(start.await_count, 2)
        await self.app.cleanup()
        self.assertEqual(runner.cleanup.await_count, 2)

    async def test_lazy_replay_pinned_even_after_start(self):
        body = {"mode": "blind-review", "captures": [self.key]}
        with patch.object(hub.cli, "start_server", return_value=(AsyncMock(), "test")) as start:
            self.assertEqual((await self.request("/api/launch", body)).status, 200)
            replay = start.await_args.kwargs["blind_reviews"]["ES"].replay
            self.assertEqual(replay.capture_sha256, self.key)
            from tests.test_wind_tunnel_saved_investigation import saved_spot_flip_events
            await write_saved_flip_fixture(self.root, saved_spot_flip_events())
            with self.assertRaises(ValueError):
                await replay.verify_capture(self.key)

    async def test_failed_start_does_not_poison_later_launch(self):
        body = {"mode": "explore", "captures": []}
        with patch.object(hub.cli, "start_server", side_effect=hub.ReceiptError("Closed")):
            self.assertEqual((await self.request("/api/launch", body)).status, 400)
        self.assertIsNone(hub.cli.child_ready.get())
        self.assertEqual((await self.request("/api/preferences", body)).status, 200)

    async def test_real_workspace_and_isolated_children(self):
        try:
            runner, url = await hub.start_workspace(self.root / "live", [("ES", self.es)], port=0)
        except PermissionError as exc:
            self.skipTest(f"Loopback binding unavailable: {exc}")
        self.addAsyncCleanup(runner.cleanup)
        root, token = url.split("/#cap=")
        headers = {"X-GEX-Capability": token}
        async with ClientSession() as client:
            async with client.get(root + "/api/workspace", headers=headers) as response:
                self.assertEqual(response.status, 200)
            for mode, ids in [("explore", []), ("blind-study", []), ("level-watchlist", [self.key])]:
                async with client.post(root + "/api/launch", headers=headers,
                                       json={"mode": mode, "captures": ids}) as response:
                    child, capability = (await response.json())["url"].split("/#cap=")
                self.assertNotEqual(token, capability)
                self.assertNotEqual(root, child)
                async with client.get(child + "/") as response:
                    self.assertEqual(response.status, 200)
                async with client.get(child + "/api/receipts", headers=headers) as response:
                    self.assertEqual(response.status, 403)
            async with client.post(root + "/api/close", headers=headers, json={}) as response:
                self.assertEqual(response.status, 200)

"""Exercise local exports without granting browser control over file names."""

import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock

from aiohttp.test_utils import make_mocked_request

from gex_terminal.decision_ledger import add_note, ledger
from gex_terminal.ledger_io import export_records, report, restore
from gex_terminal.personal_baseline import Baselines, ReceiptError, digest
from gex_terminal.wind_tunnel_cli import parser, run
from gex_terminal.wind_tunnel_workspace import create_workspace_app, TOKEN_KEY
from gex_terminal.workspace_history import History


class LedgerIOTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "home"
        self.history = History(self.path)
        self.addCleanup(self.history.close)
        self.model = Baselines(self.history, {})
        self.addCleanup(self.model.close)
        first = await self.model.start({"capture": None, "cutoff": ""})
        self.key = first["id"]
        choice = {"id": self.key, "price": 5000, "rationale": "Watch the open"}
        await self.model.submit("first", choice)
        self.assertEqual(export_records(self.history)["pending_excluded"], 1)
        await self.model.submit("final", {**choice, "price": 5002.5})
        self.destination = self.root / "recovered"

    async def test_export_round_trip_with_original_annotation_times(self):
        add_note(self.history, self.key, "Retain the first read")
        add_note(self.history, self.key, "Keep the alternative")
        archive = self.root / "decisions.json"
        self.assertEqual(await run(parser().parse_args([
            "ledger", "--workspace", str(self.path), "--output", str(archive)])), 0)
        self.assertEqual(await run(parser().parse_args([
            "restore-ledger", str(archive), "--workspace", str(self.destination)])), 0)
        fresh = History(self.destination)
        self.addCleanup(fresh.close)
        original = export_records(self.history)
        self.assertEqual(export_records(fresh), original)
        self.assertEqual(ledger(fresh), ledger(self.history))
        with self.assertRaises(ReceiptError):
            restore(original, self.destination)
        self.assertEqual(export_records(fresh), original)

    async def test_bad_archive_rejected_before_creating_destination(self):
        a = export_records(self.history)
        altered = copy.deepcopy(a)
        altered["records"][0]["receipt"]["first"]["price"] = 6000
        for mutate in (False, True):
            if mutate:
                altered.pop("sha256")
                altered["sha256"] = digest(altered)
            with self.assertRaises(ReceiptError):
                restore(altered, self.destination)
            self.assertFalse(self.destination.exists())
        (self.path / "journal-corrupt.json").write_text("{}")
        with self.assertRaises(ReceiptError):
            export_records(self.history)

    async def test_empty_and_damaged_groups_hide_net_and_bad_entries_fail(self):
        totals = report(self.history)["summary"]
        self.assertIsNone(totals["saved"]["net"])
        self.assertIsNotNone(totals["synthetic"]["net"])
        bundle = export_records(self.history)
        bundle.pop("sha256")
        bundle["records"][0]["receipt"] = None
        bundle["sha256"] = digest(bundle)
        with self.assertRaises(ReceiptError):
            restore(bundle, self.destination)
        self.assertFalse(self.destination.exists())
        (self.path / "journal-invalid.json").write_text("{}")
        self.assertIsNone(report(self.history)["summary"]["synthetic"]["net"])

    async def test_capability_and_separate_journal_preserve_receipt(self):
        app = create_workspace_app(self.path, {}, origin="http://127.0.0.1:8855")
        app.freeze()
        self.addAsyncCleanup(app.cleanup)

        async def request(endpoint="", body=None, token=True):
            headers = {"Host": "127.0.0.1:8855", "Content-Type": "application/json"}
            if token:
                headers["X-GEX-Capability"] = app[TOKEN_KEY]
            req = make_mocked_request("POST" if body else "GET", "/api/ledger" + endpoint,
                                      headers=headers, app=app, payload=Mock(
                                          readany=AsyncMock(side_effect=[json.dumps(body).encode(), b""])))
            return await app._handle(req)

        note = {"id": self.key, "text": "Review both observations"}
        for path, payload in (("", None), ("/export", None), ("/note", note)):
            self.assertEqual((await request(path, payload, False)).status, 403)
        self.assertEqual((await request("/note", {**note, "path": "/tmp/other"})).status, 400)
        self.assertEqual((await request("/note", {**note, "id": "../other"})).status, 400)
        before = json.loads((await request("/export")).body)
        self.assertEqual((await request("/note", note)).status, 200)
        data = json.loads((await request()).body)
        self.assertEqual(len(data["rows"]), 1)
        self.assertEqual(data["rows"][0]["notes"][0]["text"], note["text"])
        after = json.loads((await request("/export")).body)
        self.assertEqual(before["records"][0]["receipt"], after["records"][0]["receipt"])
        self.assertNotEqual(before["sha256"], after["sha256"])

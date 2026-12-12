"""Exercise real personal review persistence and controlled inventory/eligibility fixtures."""

import copy
from datetime import datetime
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from gex_terminal import decision_ledger as dl
from gex_terminal.personal_baseline import Baselines, digest, load_record, record_name
from gex_terminal.wind_tunnel_server import ReceiptError
from gex_terminal.workspace_history import History


class LedgerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.history = History(self.root / "original")
        self.addCleanup(self.history.close)
        api = Baselines(self.history, {})
        self.addCleanup(api.close)
        opened = await api.start({"capture": None, "cutoff": ""})
        self.key = opened["id"]
        with patch("gex_terminal.personal_baseline.secrets.choice", return_value="gamma"):
            await api.submit("first", {"id": self.key, "price": 5000, "rationale": "Opening range"})
        self.pending = dl.ledger(self.history)
        await api.submit("final", {"id": self.key, "price": 5010, "rationale": "Revised Watch"})
        self.receipt = load_record(self.history, self.key)
        self.other = History(self.root / "standalone")
        self.addCleanup(self.other.close)

    def copy_receipt(self, name, *, stamp="2026-10-12T14:00:00Z", at="2026-11-01T00:00:00Z",
                     symbol="ES", synthetic=False, control=False, version="0.8.0", invalid_delta=False):
        # Controlled ledger fixtures. Replay verification is covered separately.
        item = copy.deepcopy(self.receipt)
        item.pop("sha256")
        item["capture_sha256"] = digest(name)
        key = item["id"] = digest([item["capture_sha256"], stamp])
        shift = datetime.fromisoformat(stamp) - datetime.fromisoformat(item["chart"]["cutoff"])

        def shifted(stamp):
            return (datetime.fromisoformat(stamp) + shift).isoformat().replace("+00:00", "Z")

        item["chart"].update(symbol=symbol, synthetic=synthetic, contract=symbol + "Z6", cutoff=stamp,
                             provider="synthetic" if synthetic else "databento")
        for point in item["chart"]["prices"]:
            point["time"] = shifted(point["time"])
        for choice in ("first", "final", "closest"):
            row = item["outcome"][choice]
            row["target"] = shifted(row["target"])
            if row["first_test"]:
                row["first_test"]["as_of"] = shifted(row["first_test"]["as_of"])
        item["calculation"]["application_version"] = version
        item["first"]["locked_at"] = item["final"]["locked_at"] = at
        if control:
            item["arm"] = "chart"
            item.pop("evidence")
        if invalid_delta:
            item["outcome"]["delta"] = 1
        item["sha256"] = digest(item)
        self.other._write(record_name(key), item, create=True)
        return key

    async def test_pending_committed_and_tampered_locks(self):
        self.assertEqual(self.pending, {"rows": [], "pending": 1, "invalid": 0})
        result = dl.ledger(self.history)
        row, = result["rows"]
        self.assertTrue(row["synthetic"])
        self.assertTrue(row["gamma_available"])
        self.assertEqual((row["first"], row["final"], row["delta"]), (5000, 5010, -1))
        self.assertEqual(row["sha256"], self.receipt["sha256"])
        first = self.history.path / f"first-{self.key}.json"
        first.write_text(first.read_text().replace("Opening", "Damaged"))
        self.assertEqual(dl.ledger(self.history), {"rows": [], "pending": 0, "invalid": 1})
        first.unlink()
        self.assertEqual(dl.ledger(self.history)["invalid"], 1)
        with self.assertRaises(ReceiptError):
            dl.add_note(self.history, self.key, "Cannot annotate an invalid review")

    async def test_first_commit_wins_across_versions_and_arms_before_filtering(self):
        original = self.copy_receipt("one", stamp="2026-10-11T22:00:00Z")
        repeated = self.copy_receipt("two", at="2026-11-01T00:01:00Z", control=True, version="0.9.0")
        other_symbol = self.copy_receipt("three", symbol="NQ")
        practice = self.copy_receipt("four", synthetic=True)
        prior = self.copy_receipt("five", stamp="2026-10-11T21:59:00Z")
        rows = dl.ledger(self.other)["rows"]
        by_id = {row["id"]: row for row in rows}
        self.assertTrue(by_id[repeated]["duplicate"])
        self.assertIsNone(by_id[repeated]["gamma_available"])
        self.assertEqual(by_id[original]["session_day"], "2026-10-12")
        self.assertEqual(by_id[original]["version"], "0.8.0")
        for key in (original, prior, other_symbol, practice):
            self.assertFalse(by_id[key]["duplicate"])
        self.assertEqual(rows[-1]["id"], prior)
        totals = dl.summary(rows)
        self.assertEqual(totals["saved"]["losses"], 3)
        self.assertEqual(totals["synthetic"]["losses"], 1)
        self.assertEqual(totals["saved"]["duplicates"], 1)
        self.assertEqual(dl.summary([by_id[repeated]])["saved"]["distinct"], 0)

    async def test_distinguish_swaps_from_unchanged_and_incomplete(self):
        row, = dl.ledger(self.history)["rows"]
        rows = [row, {**row, "delta": 1}, {**row, "delta": 0},
                {**row, "delta": 0, "final": row["first"]}, {**row, "duplicate": True}]
        self.assertEqual(dl.summary(rows)["synthetic"],
                         dict(distinct=4, duplicates=1, gains=1, losses=1, ties=1, unchanged=1, unknown=0, net=0))
        rows.append({**row, "delta": None, "final": row["first"]})
        totals = dl.summary(rows)["synthetic"]
        self.assertEqual(totals["unknown"], 1)
        self.assertIsNone(totals["net"])

    async def test_malformed_missing_linked_and_rehashed_outcome_counted(self):
        valid = self.copy_receipt("valid")
        self.copy_receipt("bad", invalid_delta=True)
        (self.other.path / record_name("4" * 64)).write_bytes(b"broken")
        (self.other.path / record_name("5" * 64)).symlink_to(self.other.path / record_name(valid))
        (self.other.path / "decision-oops.json").write_bytes(b"broken")
        result = dl.ledger(self.other)
        self.assertEqual(result["invalid"], 4)
        self.assertEqual([r["id"] for r in result["rows"]], [valid])

    async def test_rehashed_nested_corruption_is_excluded(self):
        changes = [
            ("chart", "levels", None), ("chart", "prices", None), ("chart", "synthetic", False),
            ("chart", "unavailable", [None]), ("chart", "prices", 2, "time", "2027-01-01T00:00:00Z"),
            ("chart", "prices", 4, "time", "2024-01-01T00:00:00Z"),
            ("chart", "levels", 0, "price", -1), ("evidence", "levels", 0, "label", None),
            ("outcome", "closest", "price", 5011), ("outcome", "first", "observations", 0),
            ("outcome", "first", "first_test", "as_of", self.receipt["chart"]["cutoff"]),
            ("outcome", "first", "first_test", "price", 5005),
            ("outcome", "closest", "first_test", "sequence", 36),
            ("outcome", "final", "target", "2027-01-01T00:00:00Z"),
        ]
        for index, change in enumerate(changes):
            item = copy.deepcopy(self.receipt)
            item.pop("sha256")
            item["capture_sha256"] = digest(index)
            key = item["id"] = digest([item["capture_sha256"], item["chart"]["cutoff"]])
            cursor = item
            for part in change[:-2]:
                cursor = cursor[part]
            cursor[change[-2]] = change[-1]
            item["sha256"] = digest(item)
            self.other._write(record_name(key), item, create=True)
        self.assertEqual(dl.ledger(self.other), {"rows": [], "invalid": len(changes), "pending": 0})

    async def test_append_only_notes_round_trip_and_receipt_binding(self):
        first = dl.add_note(self.history, self.key, "  A note  ")
        second = dl.add_note(self.history, self.key, "Follow up")
        self.assertEqual(first["text"], "A note")
        self.assertEqual(load_record(self.history, self.key), self.receipt)
        self.other._write(record_name(self.key), self.receipt, create=True)
        for note in [second, first]:
            dl.restore_note(self.other, self.key, note)
        self.assertEqual(dl.ledger(self.history), dl.ledger(self.other))
        self.assertEqual(dl.ledger(self.other)["rows"][0]["notes"], [first, second])
        with self.assertRaises(FileExistsError):
            dl.restore_note(self.other, self.key, first)
        for text in [" ", "x\ny", "z" * 501, None, 22]:
            with self.assertRaises(ReceiptError):
                dl.add_note(self.history, self.key, text)
        with self.assertRaises(ReceiptError):
            dl.add_note(self.history, "../invalid", "blocked")
        with self.assertRaises(ReceiptError):
            dl.restore_note(self.other, self.key, {"at": "2026-01-01", "text": "missing UTC"})
        note_file = next(self.other.path.glob("journal-*"))
        note_file.write_text("{}")
        result = dl.ledger(self.other)
        self.assertEqual(result["invalid"], 1)
        self.assertEqual(len(result["rows"][0]["notes"]), 1)
        (self.other.path / record_name(self.key)).unlink()
        self.assertEqual(dl.ledger(self.other)["invalid"], 2)

    async def test_inventory_failures_are_explicit(self):
        for bound in ("MAX_ENTRIES", "MAX_BYTES", "MAX_DECISIONS"):
            with patch.object(dl, bound, 0), self.assertRaises(ReceiptError):
                dl.ledger(self.history)
        with patch.object(dl, "MAX_NOTES", 0), self.assertRaises(ReceiptError):
            dl.add_note(self.history, self.key, "over quota")
        with patch.object(dl, "MAX_DECISIONS", 1):
            dl.check_capacity(self.history, self.key)
            with self.assertRaises(ReceiptError):
                dl.check_capacity(self.history, "5" * 64)

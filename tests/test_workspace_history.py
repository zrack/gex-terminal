import tempfile
import unittest
from pathlib import Path

from gex_terminal.workspace_history import History
from gex_terminal.wind_tunnel_server import ReceiptError, ReceiptStore, assemble_receipt


class WorkspaceHistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "workspace"
        self.history = History(self.path)
        self.addCleanup(self.history.close)

    def test_selection_and_bounded_metadata_only_survive_restart(self):
        self.history.save("blind-study", ["a" * 64])
        store = ReceiptStore(self.history.store("explore"))
        try:
            for i in range(22):
                store.save(assemble_receipt(str(i), "calculate", {"request": {}, "private": 123}))
        finally:
            store.close()
        self.history.close()
        other = History(self.path)
        self.addCleanup(other.close)
        result = other.summary()
        self.assertEqual(result["preferences"], {"mode": "blind-study", "captures": ["a" * 64]})
        self.assertEqual(len(result["receipts"]), 20)
        self.assertEqual(set(result["receipts"][0]), {"id", "title", "mode", "kind", "created_at"})
        self.assertNotIn(str(self.path), str(result))

    def test_fail_closed_on_unowned_inputs_or_changed_root(self):
        with self.assertRaises(ReceiptError):
            History(self.root)
        with self.assertRaises(ReceiptError):
            self.history.store("../other")
        with self.assertRaises(ReceiptError):
            self.history.save("explore", ["path"])
        (self.path / "explore").symlink_to(self.root)
        self.assertEqual(self.history.summary()["unavailable"], ["explore"])
        self.path.rename(self.root / "prior")
        self.path.mkdir()
        with self.assertRaises(ReceiptError):
            self.history.store("explore")

    def test_review_names_do_not_reveal_decisions(self):
        store = ReceiptStore(self.history.store("decision-brief"))
        try:
            store.save(assemble_receipt("5000 broke", "decision-brief", {"request": {}}))
        finally:
            store.close()
        self.assertNotIn("5000 broke", str(self.history.summary()))

    def test_exploration_names_only_appear_inside_explore(self):
        store = ReceiptStore(self.history.store("explore"))
        try:
            store.save(assemble_receipt("ES 6000 wall", "calculate", {"request": {}}))
            self.assertNotIn("6000 wall", str(self.history.summary()))
            self.assertEqual(store.list()[0]["name"], "ES 6000 wall")
        finally:
            store.close()

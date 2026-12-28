import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from gex_terminal import pilot_kit, pilot_record, study_series


class Pilot(unittest.IsolatedAsyncioTestCase):
    async def test_distribution_and_freeze(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            await pilot_kit.prepare(root)
            await pilot_kit.inspect(root)
            registration, roster = await study_series.registered(root / "private")
            self.assertEqual(registration["result"]["eligible"], 90)
            self.assertEqual(len({x["day"] for x in roster.values()}), 30)
            self.assertEqual(len({x["user"] for x in roster.values()}), 30)
            self.assertEqual({x.name for x in (root / "participant").iterdir()}, {"consent.txt", "task.txt"})
            for f in (root / "participant").iterdir():
                self.assertNotIn("seed", f.read_text())
            with self.assertRaises((ValueError, FileExistsError)):
                await pilot_kit.prepare(root)
            (root / "participant" / "extra.json").write_text("{}")
            with self.assertRaises(ValueError):
                await pilot_kit.inspect(root)

    async def test_denominators(self):
        d = pilot_record.example()
        r = pilot_record.build(d)
        self.assertEqual(pilot_record.verify(r), r)
        self.assertEqual(r["result"]["slots"], 30)
        self.assertEqual(r["result"]["completed"], 0)
        self.assertFalse(r["result"]["outcome_authorized"])
        d["slots"].pop("R00000030")
        with self.assertRaises(ValueError):
            pilot_record.build(d)

    async def test_permissions_and_progress(self):
        for patch in ({"first": 1}, {"final": 1}, {"audio": True},
                      {"observation": True, "first": 3, "final": 2, "state": "completed"},
                      {"name": "unnecessary"}):
            d = pilot_record.example()
            d["slots"]["R00000001"].update(patch)
            with self.assertRaises(ValueError):
                pilot_record.build(d)

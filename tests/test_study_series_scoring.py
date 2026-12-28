import unittest

from gex_terminal import incremental, paired_review, reactions, study_allocation as allocation
from gex_terminal import study_scoring as scoring, study_series as series
from gex_terminal.offline_receipts import stamp
from tests.test_study_series import SeriesFixture, put, read_artifact
from tests.test_study_series_allocation import choices


class Scoring(SeriesFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        r = await series.register(self.root)
        choices(self.root, "first")
        choices(self.root, "final")
        await allocation.lock(self.root)
        await allocation.final(self.root)
        for batch, cases in series.population(self.root, r):
            prices = {}
            for k, case in cases.items():
                start = stamp(case["preset"]["result"]["cutoff"])
                prices[k] = reactions.observations(start, "ESU26", [6003]*6) if start.day == 24 else (
                    reactions.observations(start, "ESU26", [6001]*6) if start.day == 25 else None)
            put(self.root / f"paths-{batch}.json", prices)

    async def test_global_report(self):
        record = await scoring.score(self.root)
        self.assertEqual(record, await scoring.verify(self.root))
        r = record["result"]
        for arm in r["arms"].values():
            self.assertEqual((arm["assigned"], arm["scored"], arm["gains"], arm["losses"], arm["unknown"]),
                             (3, 2, 1, 1, 1))
            self.assertEqual(arm["components"], 1)
        self.assertTrue(all(c is None for c in r["contrasts"].values()))
        with self.assertRaises(FileExistsError):
            await scoring.score(self.root)
        path = self.root / "scores-000002.json"
        data = read_artifact(path)
        data["result"]["rows"]["C00000008"]["delta"] = 1
        put(path, data)
        with self.assertRaises(ValueError):
            await scoring.verify(self.root)

    async def test_conflicting_shared_paths_and_missing_rows(self):
        path = self.root / "paths-000002.json"
        d = read_artifact(path)
        d["C00000007"][0]["price"] += .25
        put(path, d)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            await scoring.score(self.root)
        del d["C00000007"]
        put(path, d)
        with self.assertRaises(ValueError):
            await scoring.score(self.root)
        self.assertFalse((self.root / "report.json").exists())
        self.assertFalse((self.root / "scores-000001.json").exists())

    async def test_missing_and_extra_batches(self):
        path = self.root / "paths-000002.json"
        path.rename(self.root / "paths-000003.json")
        with self.assertRaises(ValueError):
            await scoring.score(self.root)


class Dependence(unittest.TestCase):
    def test_connected_blocks(self):
        rows = [dict(arm="price", user=u, day=d, block=b, first=1, final=1, delta=v) for u,d,b,v in
                [(1,1,1,0), (2,2,1,0), (2,3,2,None), (3,4,2,0), (4,4,3,0), (5,5,4,0)]]
        arm = scoring.summarize(rows, paired_review.thresholds())["arms"]["price"]
        self.assertEqual(arm["components"], 2)
        self.assertEqual(arm["unknown"], 1)

    def test_precision_counts_blocks(self):
        for blocks, allowed in ((1400, False), (3829, False), (3830, True)):
            rows = [dict(arm=a, user=j, day=j, block=j//3, first=1, final=1, delta=0)
                    for a in incremental.ARMS for j in range(3*blocks)]
            result = scoring.summarize(rows, paired_review.thresholds())
            self.assertEqual(result["arms"]["price"]["components"], blocks)
            for contrast in result["contrasts"].values():
                self.assertEqual(contrast is not None, allowed)
                if allowed:
                    self.assertFalse(contrast["clears_useful_difference"])

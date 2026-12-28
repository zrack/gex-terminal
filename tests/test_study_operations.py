from gex_terminal import study_operations as ops, study_allocation, study_series
from tests.test_study_series import SeriesFixture, put, read_artifact
from tests.test_study_series_allocation import choices


class Operations(SeriesFixture):
    async def test_projection(self):
        p = ops.example()
        p.update(blocks=3830, acceptance=1, attendance=1, retention=1)
        r = ops.build(p)
        self.assertEqual(ops.verify(r), r)
        self.assertEqual(r["result"]["reviewers"], 11490)
        self.assertEqual(r["result"]["full_review_hours"], 1149)
        self.assertEqual(r["result"]["intact_blocks_expected"], 3830)
        p.update(retention=.5)
        self.assertEqual(ops.build(p)["result"]["intact_blocks_expected"], 3830/8)
        p["limits"]["max_half_width"] = .11
        with self.assertRaises(ValueError):
            ops.build(p)

    async def test_abandoned_first(self):
        await study_series.register(self.root)
        choices(self.root, "first")
        path = self.root / "first-000001.json"
        rows = read_artifact(path)
        del rows["C00000001"]
        put(path, rows)
        put(self.root / "stops.json", {"R00000001": "withdrawn"})
        r = await ops.close(self.root)
        self.assertEqual(r["result"]["eligible"], 9)
        self.assertEqual(r["result"]["first_missing"], 1)
        self.assertIsNone(r["result"]["contrasts"])
        self.assertEqual(await ops.verify_close(self.root), r)
        with self.assertRaises(ValueError):
            await study_allocation.lock(self.root)
        rows["C00000002"]["price"] += 1
        put(path, rows)
        with self.assertRaises(ValueError):
            await ops.verify_close(self.root)

    async def test_abandoned_second(self):
        await study_series.register(self.root)
        choices(self.root, "first")
        await study_allocation.lock(self.root)
        choices(self.root, "final")
        path = self.root / "final-000002.json"
        rows = read_artifact(path)
        del rows["C00000009"]
        put(path, rows)
        put(self.root / "stops.json", {"R00000002": "interrupted"})
        with self.assertRaises(ValueError):
            await ops.close(self.root)
        put(self.root / "stops.json", {"R00000003": "interrupted"})
        r = await ops.close(self.root)
        self.assertEqual(r["result"]["final_missing"], 1)
        self.assertEqual(sum(x["assigned"] for x in r["result"]["arms"].values()), 9)
        self.assertEqual(await ops.verify_close(self.root), r)
        with self.assertRaises(ValueError):
            await study_allocation.view(self.root, "R00000003", second=True)

    async def test_no_second_round_without_every_first_choice(self):
        data = {**ops.example(), "blocks": 2, "attendance": .5, "retention": 1, "setup_minutes": 0}
        result = ops.build(data)["result"]
        self.assertEqual(result["first_lock_probability"], 1/64)
        self.assertEqual(result["intact_blocks_expected"], 2/64)
        self.assertAlmostEqual(result["expected_participant_hours_including_setup"], 6*3*(.5+1/64)/60)

    async def test_early_record_in_interrupted_round(self):
        await study_series.register(self.root)
        choices(self.root, "first")
        path = self.root / "first-000001.json"
        data = read_artifact(path)
        for key in ("opened_at", "locked_at"):
            data["C00000002"][key] = data["C00000002"][key].replace("2026", "2016")
        put(path, data)
        put(self.root / "stops.json", {"R00000001": "withdrawn"})
        with self.assertRaisesRegex(ValueError, "cutoff"):
            await ops.close(self.root)

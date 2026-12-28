from gex_terminal import study_allocation as allocation, study_series as series
from tests.test_study_series import SeriesFixture, read_artifact
from tests.test_study_series_allocation import choices


class BulkViews(SeriesFixture):
    async def test_exports_match_individual_views(self):
        await series.register(self.root)
        choices(self.root, "first")
        with self.assertRaises(OSError):
            await allocation.export(self.root, self.root / "early", second=True)
        self.assertFalse((self.root / "early").exists())
        await allocation.lock(self.root)
        for second in (False, True):
            target = self.root / str(second)
            await allocation.export(self.root, target, second=second)
            with self.assertRaises(FileExistsError):
                await allocation.export(self.root, target, second=second)
            claimed = set()
            for i in range(1, 4):
                reviewer = f"R{i:08d}"
                views = {}
                for path in (target / reviewer).glob("*.json"):
                    self.assertEqual(path.stat().st_mode & 0o077, 0)
                    views.update(read_artifact(path))
                self.assertEqual(views, await allocation.view(self.root, reviewer, second=second))
                self.assertFalse(claimed.intersection(views))
                claimed.update(views)
            self.assertEqual(len(claimed), 9)

    async def test_operator_cli_chain(self):
        from gex_terminal import wind_tunnel_cli as cli
        from tests.test_study_series import put

        async def run(op, *extra):
            args = cli.parser().parse_args(["research", op, "--input", str(self.root), *extra])
            self.assertEqual(await cli.run(args), 0)

        await run("series-register")
        await run("verify-series-register")
        await run("series-export-first", "--output", str(self.root / "price"))
        choices(self.root, "first")
        await run("series-lock")
        await run("series-export-second", "--output", str(self.root / "second"))
        choices(self.root, "final")
        await run("series-final")
        for batch, cases in series.files(self.root, "population", read_artifact(self.plan)):
            put(self.root / f"paths-{batch}.json", dict.fromkeys(cases))
        await run("series-score")
        await run("verify-series-score")
        report = read_artifact(self.root / "report.json")["result"]
        self.assertTrue(all(value is None for value in report["contrasts"].values()))
        self.assertEqual(sum(v["unknown"] for v in report["arms"].values()), 9)
        with self.assertRaises(FileExistsError):
            await run("series-score")

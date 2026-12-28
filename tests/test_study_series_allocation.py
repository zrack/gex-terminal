from datetime import timedelta

from gex_terminal import incremental, study_allocation as allocation, study_series as series
from gex_terminal.offline_receipts import stamp
from tests.test_study_series import SeriesFixture, put, read_artifact


def choices(root, stage):
    for batch, cases in series.files(root, "population", read_artifact(root / "plan.json")):
        data = {}
        for key in cases:
            minute = int(key[1:]) + (0 if stage == "first" else 10)
            opening = stamp("2026-09-14T15:00:00Z") + timedelta(minutes=minute)
            data[key] = {"price": 6001 if stage == "first" else 6003, "rationale": "Synthetic choice",
                         "opened_at": opening.isoformat(), "locked_at": (opening + timedelta(minutes=1)).isoformat()}
        put(root / f"{stage}-{batch}.json", data)


class Allocation(SeriesFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        await series.register(self.root)
        choices(self.root, "first")
        choices(self.root, "final")

    async def test_reviewer_and_assignment(self):
        owner = "R00000002"
        initial = await allocation.view(self.root, owner, second=False)
        self.assertEqual(set(initial), {"C00000004", "C00000005", "C00000006"})
        for chart in initial.values():
            self.assertEqual(set(chart), {"preset", "spot", "references", "prices", "seconds", "watches"})
        with self.assertRaises(OSError):
            await allocation.view(self.root, owner, second=True)
        with self.assertRaises(ValueError):
            await allocation.view(self.root, None, second=False)
        first = await allocation.lock(self.root)
        second = await allocation.view(self.root, owner, second=True)
        self.assertEqual(set(initial), set(second))
        self.assertEqual({v["arm"] for v in second.values()}, set(incremental.ARMS))
        for chart in second.values():
            self.assertEqual("gamma" in chart, chart["arm"] == "price_em_gamma")
            self.assertEqual("projected" in chart, chart["arm"] != "price")
        assignment = first["result"]["assignment"]
        for j in range(3):
            self.assertEqual({assignment[f"C{1+j+3*i:08d}"] for i in range(3)}, set(incremental.ARMS))
        final = await allocation.final(self.root)
        self.assertEqual(final, (await allocation.finalized(self.root))[-1])
        self.assertEqual(final["inputs"]["lock"], first["sha256"])

    async def test_overlap_and_cross_batch_lock(self):
        path = self.root / "first-000002.json"
        data = read_artifact(path)
        data["C00000005"] = read_artifact(self.root / "first-000001.json")["C00000004"]
        put(path, data)
        with self.assertRaisesRegex(ValueError, "overlap"):
            await allocation.lock(self.root)
        choices(self.root, "first")
        await allocation.lock(self.root)
        end = self.root / "final-000001.json"
        data = read_artifact(end)
        data["C00000001"] = read_artifact(path)["C00000009"]
        put(end, data)
        with self.assertRaisesRegex(ValueError, "last first lock"):
            await allocation.final(self.root)

    async def test_first_choice_change_invalidates_every_reveal(self):
        await allocation.lock(self.root)
        path = self.root / "first-000002.json"
        data = read_artifact(path)
        data["C00000009"]["price"] += .25
        put(path, data)
        with self.assertRaises(ValueError):
            await allocation.view(self.root, "R00000001", second=True)

    async def test_all_permutations_are_balanced_and_repeatable(self):
        plan, roster = await series.registered(self.root)
        seen = set()
        for i in range(240):
            cfg = {**plan["inputs"], "seed": f"private-practice-{i}"}
            a = allocation.allocate(cfg, roster)
            self.assertEqual(a, allocation.allocate(cfg, dict(reversed(list(roster.items())))))
            seen.add(tuple(a[k] for k in sorted(a)))
            for field in ("day", "user"):
                for value in {row[field] for row in roster.values()}:
                    self.assertEqual({a[k] for k, row in roster.items() if row[field] == value},
                                     set(incremental.ARMS))
        self.assertEqual(len(seen), 12)

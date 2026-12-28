import json
import unittest

from gex_terminal import incremental as study
from gex_terminal.wind_tunnel_server import canonical_bytes


class Incremental(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.data = await study.example()
        self.shown = self.data["final"]["inputs"]["reveal"]
        self.lock = self.shown["inputs"]["first"]
        self.plan = self.lock["inputs"]["plan"]

    async def test_chart_and_assignment_boundary(self):
        views = study.charts(self.plan)
        self.assertEqual(len(views), 12)
        for item in views.values():
            self.assertEqual(set(item), {"preset", "prices", "spot", "references", "seconds", "watches"})
            self.assertTrue(all(offset <= 0 for offset, _ in item["prices"]))
        reveals = self.shown["result"]["views"]
        for item in reveals.values():
            self.assertEqual(item["seconds"], 60)
            self.assertEqual(item["watches"], 1)
            self.assertEqual("gamma" in item, item["arm"] == "price_em_gamma")
            self.assertEqual("projected" in item, item["arm"] != "price")
        self.assertEqual(study.first(self.lock["inputs"]), self.lock)
        self.lock["inputs"]["choices"]["C00"]["price"] = 6001.25
        with self.assertRaises(ValueError):
            await study.build(self.data)

    async def test_frozen_assignments_and_observed_visits(self):
        r = await study.build(self.data)
        self.assertEqual(await study.verify(json.loads(canonical_bytes(r))), r)
        result = r["result"]
        self.assertEqual(result["registered"], 14)
        self.assertEqual(len(result["exclusions"]), 2)
        s = result["groups"]["opening"]
        self.assertEqual([s["arms"][k]["assigned"] for k in study.ARMS], [4, 4, 4])
        self.assertEqual([result["cases"][f"C{i:02}"]["delta"] for i in range(12)],
                         [0, 1, -1, 0, 0, 1, -1, None, 0, 1, -1, None])
        self.assertTrue(all(v is None for v in s["contrasts"].values()))
        for key, case in result["cases"].items():
            spot = self.shown["result"]["views"][key]["spot"]
            self.assertEqual(abs(spot-case["control"]), case["final_distance"])

    async def test_budget_and_roll(self):
        self.data["paths"]["C00"][3]["contract"] = "ESZ26"
        case = (await study.build(self.data))["result"]["cases"]["C00"]
        self.assertIsNone(case["delta"])
        self.assertEqual(case["unknown"], "contract change")
        choices = self.lock["inputs"]["choices"]
        choices["C00"]["locked_at"] = choices["C00"]["opened_at"]
        with self.assertRaises(ValueError):
            study.first(self.lock["inputs"])

    async def test_training_overlap_and_missing_final(self):
        cfg = self.plan["inputs"]
        cfg["training"].append("2026-08-24")
        self.assertNotIn("C00", study.charts(study.register(cfg)))
        cfg["training"].pop()
        del self.data["final"]["inputs"]["choices"]["C02"]
        with self.assertRaises(ValueError):
            await study.final(self.data["final"]["inputs"])

    async def test_evidence_is_committed_before_first_watch(self):
        reveal = self.shown["inputs"]
        del reveal["evidence"]["C01"]
        with self.assertRaisesRegex(ValueError, "registered inputs"):
            await study.reveal(reveal)

    async def test_reviewers_and_observation_intervals(self):
        cfg = self.plan["inputs"]
        cfg["cases"]["C02"]["user"] = "peer"
        plan = study.register(cfg)
        first = study.first({"plan": plan, "choices": self.lock["inputs"]["choices"]})
        reveal = await study.reveal({**self.shown["inputs"], "first": first})
        for record in (plan, reveal):
            with self.assertRaisesRegex(ValueError, "--reviewer"):
                await study.reviewer_view(record)
            self.assertEqual(set(await study.reviewer_view(record, "peer")), {"C02"})
            self.assertNotIn("C02", await study.reviewer_view(record, "practice"))
        cfg["cases"]["ESU26-2026-08-24.csv"] = cfg["cases"].pop("C00")
        with self.assertRaisesRegex(ValueError, "opaque"):
            study.register(cfg)

    async def test_batch_lock_and_overlap(self):
        final = self.data["final"]["inputs"]
        first = self.lock["inputs"]
        final["choices"]["C00"] = first["choices"]["C01"]
        with self.assertRaisesRegex(ValueError, "last first lock"):
            await study.final(final)
        final["choices"]["C00"] = final["choices"]["C01"]
        with self.assertRaisesRegex(ValueError, "overlap"):
            await study.final(final)
        first["choices"]["C00"] = first["choices"]["C01"]
        with self.assertRaisesRegex(ValueError, "overlap"):
            study.first(first)

    async def test_submicrosecond_path_is_unknown(self):
        self.data["paths"]["C00"][-1]["time"] = "2026-08-24T14:30:00.000000001Z"
        cases = (await study.build(self.data))["result"]["cases"]
        self.assertEqual(cases["C00"]["unknown"], "invalid observation time")
        self.assertIsNotNone(cases["C01"]["delta"])

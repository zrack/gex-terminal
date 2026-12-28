import unittest

from gex_terminal import incremental, paired_review, study_feasibility as planner


class Feasibility(unittest.TestCase):
    def test_against_scorer(self):
        for n, allowed in ((333, False), (3829, False), (3830, True), (4200, True)):
            data = planner.example()
            rows = []
            for arm in incremental.ARMS:
                data["arms"][arm] = {"assigned": n, "components": [1] * n}
                rows.extend(dict(user=j, day=j, arm=arm, first=1, final=1, delta=0) for j in range(n))
            receipt = planner.build(data)
            self.assertEqual(planner.verify(receipt), receipt)
            r = receipt["result"]
            self.assertEqual(r["balanced_min_effective_per_arm"], 3830)
            actual = paired_review.summarize(rows, incremental.ARMS, data["limits"])
            for name, test in r["contrasts"].items():
                self.assertEqual(test["feasible"], allowed)
                self.assertEqual(actual["contrasts"][name] is not None, allowed)
                self.assertAlmostEqual(test["half_width"], actual["arms"]["price"]["half_width"] * 2)

    def test_custom_boundary_uses_scorer_rounding(self):
        data = planner.example()
        data["limits"]["max_half_width"] = .09998686149954111
        rows = []
        for arm in incremental.ARMS:
            data["arms"][arm] = {"assigned": 3831, "components": [1] * 3831}
            rows.extend(dict(user=j, day=j, arm=arm, first=1, final=1, delta=0) for j in range(3831))
        actual = paired_review.summarize(rows, incremental.ARMS, data["limits"])
        forecast = planner.build(data)["result"]
        for name, test in forecast["contrasts"].items():
            self.assertEqual(test["feasible"], actual["contrasts"][name] is not None)
            self.assertEqual(test["half_width"], 2 * actual["arms"]["price"]["half_width"])

    def test_coverage_and_links(self):
        d = planner.example()
        d["arms"]["price"]["components"] = [3990]
        d["arms"]["price_em_gamma"]["components"].pop()
        r = planner.build(d)["result"]
        self.assertEqual(r["arms"]["price"]["effective"], 1)
        self.assertEqual(r["arms"]["price_em"]["coverage"], .95)
        self.assertFalse(any(x["feasible"] for x in r["contrasts"].values()))
        d["arms"]["price"]["components"] = []
        self.assertIsNone(planner.build(d)["result"]["arms"]["price"]["half_width"])

    def test_floor_and_invalid_inputs(self):
        for key, value in (("min_per_arm", 29), ("max_half_width", .101),
                           ("coverage", .94), ("useful_difference", .049)):
            d = planner.example()
            d["limits"][key] = value
            with self.assertRaises(ValueError):
                planner.build(d)
        for sizes in ([4201], [True], [0], [-1]):
            d = planner.example()
            d["arms"]["price"]["components"] = sizes
            with self.assertRaises(ValueError):
                planner.build(d)

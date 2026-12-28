import math
import unittest

from gex_terminal import methods_review as methods


class Methods(unittest.TestCase):
    def test_widths(self):
        for n in (10, 100, 2548, 3829, 3830):
            widths = methods.widths(n, 0)
            self.assertAlmostEqual(widths["reference"], 2*math.sqrt(2*math.log(120)/n))
            self.assertAlmostEqual(widths["direct"], math.sqrt(8*math.log(80)/n))
            self.assertAlmostEqual(widths["variance"], 28*math.log(160)/(3*(n-1)))
            self.assertEqual(widths["reference"] <= .1, n >= 3830)

    def test_synthetic_only(self):
        data = methods.example()
        for patch in ({"origin": "authorized-history"}, {"results": []},
                      {"limits": {**data["limits"], "max_half_width": .11}}):
            with self.assertRaises(ValueError):
                methods.build({**data, **patch})
        r = methods.build(data)
        self.assertEqual(methods.verify(r), r)
        x = r["result"]
        self.assertFalse(x["promotion_allowed"])
        self.assertEqual(x["randomization"]["squares"], 12)
        self.assertTrue(all(not row["adopted"] for row in x["candidates"].values()))
        self.assertFalse(x["stress"]["informative_missing"]["assumptions_met"])
        self.assertLess(x["stress"]["hidden_link"]["simultaneous_capture"]["direct"], .95)
        r["result"]["promotion_allowed"] = True
        with self.assertRaises(ValueError):
            methods.verify(r)

    def test_conservative_reference_and_invalid_independence(self):
        data = {**methods.example(), "blocks": 601}
        r = methods.build(data)["result"]
        self.assertEqual(r["reference_blocks_for_width"], 3830)
        self.assertEqual(r["candidates"]["direct"]["equal_block_minimum_for_width"], 3506)
        self.assertEqual(r["randomization"]["exact_tail_fraction"], .5)
        stress = r["stress"]
        self.assertEqual(stress["heterogeneous"]["true_contrasts"], [-1/601, 1/601])
        self.assertEqual(stress["hidden_link"]["simultaneous_capture"]["variance"], 0)
        self.assertFalse(stress["hidden_link"]["assumptions_met"])
        self.assertEqual(stress["adverse"]["true_contrasts"], [-.2, -.2])

    def test_reference_rounding(self):
        from gex_terminal import study_feasibility
        d = study_feasibility.example()
        d["limits"]["max_half_width"] = .09998686149954111
        for arm in d["arms"]:
            d["arms"][arm] = dict(assigned=3*3831, components=[3]*3831)
        x = next(iter(study_feasibility.build(d)["result"]["contrasts"].values()))
        self.assertEqual(methods.widths(3831, 0)["reference"], x["half_width"])

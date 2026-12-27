import unittest
from gex_terminal import calibration as cal


class Calibration(unittest.TestCase):
    def test_distinct_horizons(self):
        r = cal.build(cal.example())
        self.assertEqual(cal.verify(r), r)
        self.assertEqual(r["result"]["horizons"]["daily"]["coverage"], .5)
        daily = r["result"]["cases"]["daily"]
        self.assertTrue(daily["close_inside"])
        self.assertTrue(daily["edges"]["lower_wall"]["touch"])
        self.assertFalse(daily["edges"]["lower_wall"]["breach"])
        self.assertTrue(daily["edges"]["upper_wall"]["reentry"])
        self.assertEqual(daily["edges"]["upper_wall"]["first_reaction"]["status"], "continuation")
        self.assertEqual(daily["edges"]["lower_wall"]["first_reaction"]["status"], "rejection")
        self.assertAlmostEqual(daily["max_excursion_em"], 64 / 60)
        self.assertFalse(r["result"]["cases"]["weekly"]["edges"]["upper_wall"]["touch"])

    def test_missing_and_tamper(self):
        d = cal.example()
        points = next(iter(d["paths"]["daily"].values()))
        points.pop(4)
        self.assertEqual(cal.build(d)["result"]["cases"]["daily"]["unknown"], "coverage gap")
        d["plan"]["inputs"]["cases"][0]["map"]["inputs"]["vol_percent"] = 30
        with self.assertRaises(ValueError):
            cal.build(d)

    def test_no_touch_and_outside(self):
        d = cal.example()
        points = next(iter(d["paths"]["daily"].values()))
        for p in points:
            p["price"] = 6025
        self.assertFalse(any(e["touch"] for e in cal.build(d)["result"]["cases"]["daily"]["edges"].values()))
        points[-1]["price"] = 6086
        self.assertEqual(cal.build(d)["result"]["horizons"]["daily"]["outside"], 1)

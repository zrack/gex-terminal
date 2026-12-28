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

    def test_exclude_stale_and_refuse_reanchored_plan(self):
        from copy import deepcopy
        from gex_terminal import expected_move as em
        d = cal.example()
        plan = d["plan"]["inputs"]
        day = plan["cases"][0]
        original = day["map"]
        stale = deepcopy(original["inputs"])
        stale["projection"]["spx_at"] = "2026-08-21T18:00:00Z"
        day["map"] = em.build(stale)
        d["plan"] = cal.register(plan)
        r = cal.build(d)["result"]
        self.assertEqual(r["horizons"]["daily"]["scored"], 0)
        self.assertIn("stale", r["cases"]["daily"]["unknown"])
        instant = "2026-08-24T13:30:00Z"
        day["map"] = em.build({**original["inputs"], "original": original, "reason": "gap",
                               "cutoff": instant, "anchor_at": instant, "vol_at": instant,
                               "projection": em.projection_input("ESU26", instant, 6020, 6000)})
        with self.assertRaisesRegex(ValueError, "re-anchor"):
            cal.register(plan)

    def test_predeclared_crossing_and_ids(self):
        d = cal.example()
        cfg = d["plan"]["inputs"]
        self.assertEqual(cfg["reaction"]["first_touch"], "at or beyond")
        for p in next(iter(d["paths"]["daily"].values())):
            p["price"] = 6084.75
        edge = cal.build(d)["result"]["cases"]["daily"]["edges"]["upper_wall"]
        self.assertFalse(edge["touch"])
        self.assertEqual(edge["first_reaction"]["status"], "no touch")
        cfg["reaction"]["first_touch"] = "within one tick"
        with self.assertRaises(ValueError):
            cal.register(cfg)
        cfg["reaction"]["first_touch"] = "at or beyond"
        for invalid in (1, "   "):
            cfg["cases"][0]["id"] = invalid
            with self.assertRaises(ValueError):
                cal.register(cfg)

    def test_consistent_paths_and_bad_clock(self):
        import json
        d = json.loads(json.dumps(cal.example()))
        point = next(iter(d["paths"]["daily"].values()))[0]
        point["price"] += 1
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            cal.build(d)
        point["time"] = "2026-08-24T13:30"
        r = cal.build(d)["result"]["cases"]
        self.assertEqual(r["daily"]["unknown"], "invalid observation time")
        self.assertIsNone(r["weekly"]["unknown"])

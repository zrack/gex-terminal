import unittest

from gex_terminal.expected_move import build, example, verify


class NativeTests(unittest.TestCase):
    def test_references(self):
        d = example()
        r = build(d)
        maps = r["result"]["maps"]
        for actual, expected in zip(maps["daily"]["spx"].values(), (5940, 5970, 6000, 6030, 6060)):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(round(maps["weekly"]["em"], 2), 134.16)
        self.assertNotEqual(maps["weekly"]["em"], 134.16)
        d["sessions"].pop()
        self.assertAlmostEqual(build(d)["result"]["maps"]["weekly"]["em"], 120)
        self.assertEqual(verify(r), r)

    def test_unavailable(self):
        for patch in ({"anchor": 0}, {"vol_percent": None}, {"vol_at": "2026-08-21T20:01:00Z"},
                      {"anchor_at": "2026-08-20T20:00:00Z"}):
            self.assertFalse(build({**example(), **patch})["result"]["maps"])


class ProjectionTests(unittest.TestCase):
    def test_basis(self):
        d = example()
        for es, upper in [(6025, 6085), (5975, 6035)]:
            d["projection"]["es"] = es
            self.assertAlmostEqual(build(d)["result"]["maps"]["daily"]["es"]["upper_wall"], upper)
        for patch in ({"es_contract": "ESZ26"}, {"contract": "ES"}, {"spx": None},
                      {"spx_at": "2026-08-21T19:00:00Z"}, {"es_at": "2026-08-21T20:00:01Z"}):
            result = build({**d, "projection": {**d["projection"], **patch}})["result"]
            self.assertNotIn("es", result["maps"]["daily"])
            self.assertIn("spx", result["maps"]["daily"])

    def test_separate_open(self):
        from gex_terminal.expected_move import projection_input
        original = build(example())
        t = "2026-08-24T13:30:00Z"
        opened = build({**example(), "original": original, "reason": "Gap of 15 points",
                        "anchor": 6015, "vol_percent": 17, "anchor_at": t, "vol_at": t,
                        "cutoff": t, "projection": projection_input("ESU26", t, 6039, 6015)})
        self.assertEqual(verify(opened)["result"]["basis"], 24)
        self.assertEqual(verify(original), build(example()))
        opened["result"]["basis"] = 25
        with self.assertRaises(ValueError):
            verify(opened)

    def test_after_hours_and_incomplete_calendar(self):
        from gex_terminal.expected_move import projection_input
        d = example()
        for instant in ("2026-08-24T12:00:00Z", "2026-08-24T19:00:00Z"):
            d["short_sessions"] = ["2026-08-24"]
            d["projection"] = projection_input("ESU26", instant, 6025, 6000)
            self.assertNotIn("basis", build(d)["result"])
        d["sessions"] = []
        with self.assertRaises(ValueError):
            build(d)

    def test_later_basis_and_parent_cannot_leak(self):
        from gex_terminal.expected_move import projection_input
        d = example()
        t = "2026-08-28T19:59:00Z"
        late = build({**d, "projection": projection_input("ESU26", t, 6050, 6000)})
        self.assertNotIn("es", late["result"]["maps"]["daily"])
        self.assertIn("es", late["result"]["maps"]["weekly"])
        opening = "2026-08-24T13:30:00Z"
        with self.assertRaisesRegex(ValueError, "known"):
            build({**d, "original": late, "reason": "gap", "cutoff": opening,
                   "vol_at": opening, "anchor_at": opening,
                   "projection": projection_input("ESU26", opening, 6025, 6000)})

    def test_delivery_date_and_precision(self):
        d = example()
        for patch in [{"contract": "ESM25", "es_contract": "ESM25"}, {"active_on": "2026-08-20"}]:
            self.assertNotIn("basis", build({**d, "projection": {**d["projection"], **patch}})["result"])
        with self.assertRaises(ValueError):
            build({**d, "vol_at": "2026-08-21T20:00:00.000000999Z"})

    def test_close_includes_only_the_exact_boundary(self):
        from gex_terminal.expected_move import projection_input
        for short, hour in (([], 20), (["2026-08-24"], 17)):
            for suffix, valid in (("", True), (".000001", False)):
                ts = f"2026-08-24T{hour}:00:00{suffix}Z"
                record = build({**example(), "short_sessions": short,
                                "projection": projection_input("ESU26", ts, 6025, 6000)})
                self.assertEqual("basis" in record["result"], valid)
        with self.assertRaises(ValueError):
            build({**example(), "prior_close": "2026-08-21T20:00:00.001Z"})

import unittest

from gex_terminal import history_audit as audit


class HistoryAudit(unittest.TestCase):
    def test_synthetic_inventory(self):
        r = audit.build(audit.example())
        self.assertEqual(audit.verify(r), r)
        x = r["result"]
        self.assertEqual(x["horizons"]["daily"]["registered"], 2)
        self.assertEqual(x["horizons"]["daily"]["complete"], 1)
        self.assertEqual(x["horizons"]["weekly"]["complete"], 1)
        self.assertEqual(x["cases"]["daily"]["basis"], 25)
        self.assertEqual(x["distinct_complete_dates"], 4)
        self.assertFalse(x["empirical_use_authorized"])
        self.assertIn("missing map", x["cases"]["missing"]["issues"])

    def test_late_and_unknown_inputs(self):
        d = audit.example()
        d["availability"]["daily"]["es"] = "2026-08-21T20:00:01Z"
        d["availability"]["weekly"]["volatility"] = None
        r = audit.build(d)["result"]
        self.assertIn("late es", r["cases"]["daily"]["issues"])
        self.assertIn("unknown volatility", r["cases"]["weekly"]["issues"])
        self.assertEqual(r["distinct_complete_dates"], 0)

    def test_session_gaps_and_wrong_contract(self):
        d = audit.example()
        day = sorted(d["sessions"])[0]
        d["sessions"][day]["times"].pop(1)
        self.assertEqual(audit.build(d)["result"]["horizons"]["weekly"]["complete"], 0)
        d["sessions"][day]["contract"] = "ESZ26"
        self.assertIn("contract mismatch", audit.build(d)["result"]["cases"]["daily"]["issues"])

    def test_rights_and_holdout(self):
        d = audit.example()
        d["sources"]["spx"]["uses"]["retention"] = "unknown"
        self.assertIn("spx/retention", audit.build(d)["result"]["rights_blockers"])
        d["splits"]["weekly"] = "train"
        with self.assertRaises(ValueError):
            audit.build(d)

    def test_missing_manifest_is_not_a_smaller_population(self):
        d = audit.example()
        del d["availability"]["missing"]
        with self.assertRaises(ValueError):
            audit.build(d)

    def test_reconcile_shared_prints_and_retain_missing_basis(self):
        from copy import deepcopy
        from gex_terminal import expected_move, calibration
        d = audit.example()
        cfg = d["plan"]["inputs"]
        row = cfg["cases"][0]
        raw = deepcopy(row["map"]["inputs"])
        raw["projection"]["es"] = 6500
        raw["projection"]["es_at"] = "2026-08-21T13:00:00-07:00"
        row["map"] = expected_move.build(raw)
        d["plan"] = calibration.register(cfg)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            audit.build(d)
        del raw["projection"]
        row["map"] = expected_move.build(raw)
        d["plan"] = calibration.register(cfg)
        self.assertIn("missing synchronized prices or contract", audit.build(d)["result"]["cases"]["daily"]["issues"])

    def test_no_label_objects_in_clocks(self):
        d = audit.example()
        d["availability"]["missing"]["anchor"] = {"price": 6175}
        with self.assertRaises(ValueError):
            audit.build(d)
        d = audit.example()
        d["sessions"]["2026-08-24"]["times"][0] = {"price": 6175}
        with self.assertRaises(ValueError):
            audit.build(d)

    def test_calendar_keys_cannot_hide_outcomes(self):
        from gex_terminal import expected_move, calibration
        d = audit.example()
        cfg = d["plan"]["inputs"]
        row = cfg["cases"][0]
        row["map"] = expected_move.build({**row["map"]["inputs"],
                                          "short_sessions": {"2026-08-25": {"price": 6175}}})
        d["plan"] = calibration.register(cfg)
        with self.assertRaisesRegex(ValueError, "calendar dates"):
            audit.build(d)

import unittest

from gex_terminal import methods_review, pilot_record, study_decision as decision, study_operations


class Decision(unittest.TestCase):
    def test_reference_ceiling(self):
        r = decision.build(decision.example())
        self.assertEqual(r, decision.verify(r))
        x = r["result"]
        self.assertEqual(x["weekday_ceiling"], 7645)
        self.assertEqual(x["maximum_blocks"], 2548)
        self.assertEqual(x["required_distinct_dates"], 11490)
        self.assertEqual(x["minimum_cases"], 34470)
        self.assertAlmostEqual(x["best_half_width"], .12260249283323411)
        self.assertEqual(x["historical_design"], "abandon")
        self.assertEqual(x["confirmatory_study"], "defer")
        self.assertFalse(any(x["authorizations"].values()))

    def test_no_promoting_perfect_practice(self):
        d = decision.example()
        log = pilot_record.example()
        for slot in log["slots"].values():
            slot.update(observation=True, first=3, final=3, state="completed", understood=True)
        d["pilot"] = pilot_record.build(log)
        d["operations"] = study_operations.build({**d["operations"]["inputs"],
                                                  "attendance": 1, "acceptance": 1, "retention": 1})
        r = decision.build(d)["result"]
        self.assertEqual(r["confirmatory_study"], "defer")
        self.assertFalse(any(r["authorizations"].values()))

    def test_reject_edited_or_inconsistent_evidence(self):
        d = decision.example()
        with self.assertRaises(ValueError):
            decision.build({**d, "as_of": "2100-01-01"})
        with self.assertRaises(ValueError):
            decision.build({**d, "owner_approved": True})
        method = methods_review.example()
        method["limits"]["coverage"] = 1
        with self.assertRaises(ValueError):
            decision.build({**d, "methods": methods_review.build(method)})
        d["history"]["result"]["empirical_use_authorized"] = True
        with self.assertRaises(ValueError):
            decision.build(d)

    def test_join_checks_days_even_without_a_map(self):
        from gex_terminal import calibration, history_audit
        d = decision.example()
        for when in ("1997-09-08", "2027-08-25"):
            inv = history_audit.example()
            config = inv["plan"]["inputs"]
            config["cases"][2]["day"] = when
            inv["plan"] = calibration.register(config)
            with self.assertRaisesRegex(ValueError, "frozen review period"):
                decision.build({**d, "history": history_audit.build(inv)})
        inv = history_audit.example()
        inv["availability"]["missing"]["es"] = "2027-08-25T20:00:00Z"
        with self.assertRaisesRegex(ValueError, "frozen review period"):
            decision.build({**d, "history": history_audit.build(inv)})

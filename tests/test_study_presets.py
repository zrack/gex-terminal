import unittest

from gex_terminal.study_presets import build, example, verify


class PresetTests(unittest.TestCase):
    def test_open(self):
        d = example()
        r = build(d)
        self.assertEqual(verify(r), r)
        levels = r["result"]["references"]
        self.assertEqual(levels["personal"], 6003)
        self.assertEqual(levels["or30_high"], 6000.5)
        self.assertIsNone(levels["pivot"])
        d["prices"].pop(2)
        self.assertFalse(build(d)["result"]["eligible"])
        d["prices"][-1]["contract"] = "ESZ26"
        with self.assertRaises(ValueError):
            build(d)

    def test_completed_bars(self):
        from datetime import timedelta
        from gex_terminal.price_levels import calculate_levels
        from gex_terminal.offline_receipts import stamp
        d = example(preset="ema")
        r = build(d)["result"]
        self.assertTrue(r["eligible"])
        self.assertEqual(r["references"]["ema8"], 6000.25)
        levels = calculate_levels([(stamp(t["time"]), t["price"], None) for t in d["prices"]],
                                  stamp(r["cutoff"]) - timedelta(minutes=1), "ES")
        self.assertNotIn("ema8", [x["id"] for x in levels["levels"]])
        del d["prices"][2:4]
        self.assertFalse(build(d)["result"]["eligible"])

    def test_cutoff_applies_to_every_observation_in_receipt(self):
        for patch in ({"time": "2026-08-24T14:00:01Z"}, {"contract": "ESZ26"}):
            d = example()
            d["personal"].update(patch)
            with self.assertRaises(ValueError):
                build(d)
        d = example()
        d["prices"][-1]["time"] = "2026-08-24T14:00:00.000000001Z"
        with self.assertRaises(ValueError):
            build(d)

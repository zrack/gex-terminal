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

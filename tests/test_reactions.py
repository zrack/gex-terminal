import unittest

from gex_terminal import reactions


class Reactions(unittest.TestCase):
    def test_cases(self):
        d = reactions.example()
        r = reactions.build(d)
        self.assertEqual(reactions.verify(r), r)
        self.assertEqual(r["result"]["status"], "rejection")
        self.assertEqual(r["result"]["adverse"], 3)
        self.assertEqual(r["result"]["fixed_move"], 1)
        for price, status in [(6004, "continuation"), (6001, "unresolved")]:
            d["prices"][2]["price"] = price
            self.assertEqual(reactions.build(d)["result"]["status"], status)
        d["prices"][1]["price"] = 5998
        self.assertEqual(reactions.build(d)["result"]["status"], "no touch")
        d["prices"].pop(2)
        self.assertEqual(reactions.build(d)["result"]["status"], "coverage gap")

    def test_registration_and_observation_times(self):
        d = reactions.example()
        with self.assertRaises(ValueError):
            reactions.register({**d["plan"]["inputs"], "direction": True})
        d["prices"][1]["time"] = "malformed"
        self.assertEqual(reactions.build(d)["result"]["status"], "invalid observation time")

import unittest

from gex_terminal import paired_review as paired
from gex_terminal.wind_tunnel_server import digest


class Pairs(unittest.IsolatedAsyncioTestCase):
    async def test_original_ledger(self):
        data = await paired.example()
        saved = digest(data)
        record = paired.build(data)
        self.assertEqual(paired.verify(record), record)
        group = record["result"]["groups"]["practice/opening"]
        self.assertEqual(group["rows"][0]["delta"], -1)
        self.assertEqual(sum(x["losses"] for x in group["arms"].values()), 1)
        self.assertIsNone(group["contrasts"]["gamma minus chart"])
        self.assertEqual(saved, digest(data))

    def test_repeated_people_are_not_independent_samples(self):
        rows = [dict(user="one", day=i, arm="a", first=1, final=1, delta=0) for i in range(500)]
        s = paired.summarize(rows, ["a", "b"], paired.thresholds())
        self.assertEqual(s["arms"]["a"]["components"], 1)
        self.assertIsNone(s["arms"]["a"]["mean_change"])

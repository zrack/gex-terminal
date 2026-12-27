import unittest

from gex_terminal import confluence, expected_move


class ConfluenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_boundaries(self):
        d = await confluence.example()
        ref = d["observations"][0]
        d["observations"].extend([ref, {**ref, "price": 6000.75}, {**ref, "price": None},
                                  {**ref, "contract": "ESZ26"}, {**ref, "as_of": "2026-09-04T13:34:00Z"}])
        record = await confluence.build(d)
        self.assertEqual(await confluence.verify(record), record)
        r = record["result"]
        self.assertEqual(len(r["clusters"]), 1)
        cluster = r["clusters"][0]
        self.assertEqual(len(cluster["sources"]), 3)
        self.assertEqual(cluster["span"], .5)
        self.assertEqual({r["levels"][i]["sign"] for i in cluster["members"]}, {-1, 1, None})
        self.assertEqual(r["levels"][16]["ticks"], -18)
        self.assertEqual([i["status"] for i in r["levels"][17:]],
                         ["duplicate", "aligned", "missing", "contract mismatch", "stale or different cutoff"])
        self.assertNotIn(18, cluster["members"])

    async def test_unaligned(self):
        d = await confluence.example()
        for patch in ({"contract": "ESZ26"}, {"contract_checkpoint": "other"}):
            self.assertFalse((await confluence.build({**d, **patch}))["result"]["clusters"])
        m = d["map"]["inputs"]
        m["projection"]["spx"] = None
        self.assertFalse((await confluence.build({**d, "map": expected_move.build(m)}))["result"]["clusters"])

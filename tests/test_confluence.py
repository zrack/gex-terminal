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

    async def test_derived_sources_and_mismatch(self):
        d = await confluence.example()
        ref = d["observations"][0]
        for alias in (d["map"]["sha256"], "SHA256:" + d["contract_checkpoint"].upper(),
                      "  ES  OPTIONS ", " Synthetic  notebook "):
            d["observations"].append({**ref, "source": alias})
        r = (await confluence.build(d))["result"]
        self.assertTrue(all(v["status"] == "duplicate" for v in r["levels"][-4:]))
        r = (await confluence.build({**d, "contract": "ESZ26"}))["result"]
        self.assertTrue(all(v["points"] is None and v["status"] != "aligned" for v in r["levels"]))
        self.assertEqual(r["levels"][0]["contract"], "ESU26")
        ref["as_of"] = "2026-09-04T13:35:00.000000001Z"
        with self.assertRaises(ValueError):
            await confluence.build(d)

    async def test_effective_origin_and_defaults(self):
        from tests.test_wind_tunnel_models import saved_checkpoint
        from gex_terminal.wind_tunnel_checkpoint import checkpoint_sha256
        from gex_terminal import model_agreement

        d = await confluence.example()
        m = d["map"]["inputs"]
        m["projection"]["es"] = 6000
        d["map"] = expected_move.build(m)
        for symbol in ("NQ", "ES"):
            checkpoint = await saved_checkpoint(symbol, unpriced=False)
            checkpoint["rows"][0]["iv_source"] = "configured_default"
            checkpoint["sha256"] = checkpoint_sha256(checkpoint)
            d["agreement"] = await model_agreement.build({"terminal_checkpoint": checkpoint})
            d["contract_checkpoint"] = checkpoint["sha256"]
            if symbol == "NQ":
                with self.assertRaisesRegex(ValueError, "ES checkpoint"):
                    await confluence.build(d)
        d["map"] = expected_move.build(m)
        r = (await confluence.build(d))["result"]
        self.assertIsNone(r["unavailable"])
        self.assertIn("stale or incomplete pricing", {v["status"] for v in r["levels"]})
        m["origin"] = "authorized-history"
        d["map"] = expected_move.build(m)
        r = (await confluence.build(d))["result"]
        self.assertEqual(r["unavailable"], "incompatible source populations")
        self.assertFalse(r["clusters"])

    async def test_model_population_mismatch_cannot_generate_clusters(self):
        from gex_terminal import model_agreement
        d = await confluence.example()
        d["agreement"] = await model_agreement.build({**model_agreement.example(), "checkpoint": 31})
        r = d["agreement"]["result"]
        d["contract_checkpoint"] = r["source"]["checkpoint_sha256"]
        projection = expected_move.projection_input("ESU26", r["source"]["as_of"], r["spot"], r["spot"] - 30)
        d["map"] = expected_move.build({**d["map"]["inputs"], "projection": projection})
        output = (await confluence.build(d))["result"]
        self.assertIn("Different", output["unavailable"])
        self.assertFalse(output["clusters"])
        self.assertFalse(any(row["status"] == "aligned" for row in output["levels"]))

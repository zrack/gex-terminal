import unittest

from gex_terminal import model_agreement as agreement, wind_tunnel


class AgreementTests(unittest.IsolatedAsyncioTestCase):
    async def test_columns(self):
        r = await agreement.build(agreement.example())
        for c in r["result"]["models"]:
            standalone = await wind_tunnel.calculate({**agreement.example(), "model": c["model"]})
            self.assertEqual(c["net_usd_per_percent"], standalone["baseline"]["summary"]["total_net_gex"])
            self.assertEqual(c["gamma_wall"], 6000)
        self.assertEqual(await agreement.verify(r), r)

    async def test_votes(self):
        r = (await agreement.build(agreement.example()))["result"]
        self.assertTrue(r["walls"]["unanimous"])
        self.assertEqual(len(r["signs"]["groups"]["-1"]), 2)
        self.assertFalse(r["signs"]["unanimous"])
        r["models"][0]["status"] = "no_data"
        r["models"][1]["sign"] = 0
        self.assertEqual(agreement.support(r["models"], "sign")["available"], 2)
        self.assertIn("0", agreement.support(r["models"], "sign")["groups"])
        self.assertFalse(agreement.support(r["models"], "gamma_wall")["unanimous"])

    async def test_remove(self):
        r = await agreement.build(agreement.example())
        self.assertEqual([m["without_nearest"]["gamma_wall"] for m in r["result"]["models"]],
                         [5950, 6050, 6050])
        self.assertIn("unavailable", (await agreement.build({"session": "zero-gamma-flip"}))["result"])

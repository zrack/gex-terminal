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

import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from gex_terminal import study_series as series
from gex_terminal.wind_tunnel_cli import read_artifact


def put(path, data):
    path.write_text(json.dumps(data))


class SeriesFixture(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        await series.example(self.root)
        self.plan = self.root / "plan.json"
        self.one = self.root / "population-000001.json"
        self.two = self.root / "population-000002.json"


class Registration(SeriesFixture):
    async def test_lock_and_verify(self):
        first = await series.register(self.root)
        self.assertEqual(first["schema"], "gex-terminal.series-registration.v2")
        self.assertEqual(first["result"]["eligible"], 9)
        self.assertEqual(len(first["result"]["batches"]), 2)
        self.assertEqual((await series.registered(self.root))[0], first)
        with self.assertRaises(FileExistsError):
            await series.register(self.root)
        d = read_artifact(self.two)
        d["C00000009"]["evidence"] = {}
        put(self.two, d)
        with self.assertRaises(ValueError):
            await series.registered(self.root)

    async def test_population_identity(self):
        a, b = read_artifact(self.one), read_artifact(self.two)
        key = next(iter(b))
        duplicate = copy.deepcopy(b)
        duplicate[key] = next(iter(a.values()))
        put(self.two, duplicate)
        with self.assertRaises(ValueError):
            await series.register(self.root)
        put(self.two, {**b, next(iter(a)): b.pop(key)})
        with self.assertRaises(ValueError):
            await series.register(self.root)
        self.two.unlink()
        with self.assertRaises((OSError, ValueError)):
            await series.register(self.root)

    async def test_governance(self):
        plan = read_artifact(self.plan)
        for patch in ({"origin": "authorized-history"}, {"watch_budget": 2},
                      {"limits": {**plan["limits"], "coverage": .94}},
                      {"stopping": "when favorable"}, {"registered": 8}):
            put(self.plan, {**plan, **patch})
            with self.assertRaises(ValueError):
                await series.register(self.root)
        self.assertFalse((self.root / "registration.json").exists())

    async def test_bounded_batches(self):
        d = read_artifact(self.one)
        put(self.one, {f"C{i:08d}": next(iter(d.values())) for i in range(1001)})
        with self.assertRaisesRegex(ValueError, "1,000"):
            await series.register(self.root)

    async def test_fixed_exclusions(self):
        d = read_artifact(self.one)
        d["C00000001"]["familiar"] = True
        put(self.one, d)
        result = (await series.register(self.root))["result"]
        self.assertEqual(result["eligible"], 0)
        self.assertEqual(result["exclusions"]["C00000001"], "familiar")
        self.assertEqual(len(result["exclusions"]), 9)

    async def test_more_than_one_thousand_cases(self):
        plan = read_artifact(self.plan)
        source = {**read_artifact(self.one), **read_artifact(self.two)}
        rows = []
        for block in range(112):
            for j, case in enumerate(source.values()):
                rows.append((f"C{len(rows)+1:08d}", {**case, "block": f"B{block+1:08d}",
                                                     "user": f"R{block*3+j//3+1:08d}"}))
        put(self.plan, {**plan, "registered": len(rows)})
        put(self.one, dict(rows[:1000]))
        put(self.two, dict(rows[1000:]))
        r = await series.register(self.root)
        self.assertEqual(r["result"]["eligible"], 1008)
        self.assertEqual(sum(len(c) for _, c in series.population(self.root, r)), 1008)

    async def test_no_later_labels_or_date_keys(self):
        from gex_terminal import expected_move
        a, b = read_artifact(self.one), read_artifact(self.two)
        put(self.one, {"C20260824": a["C00000001"], **dict(list(a.items())[1:])})
        with self.assertRaises(ValueError):
            await series.register(self.root)
        for case in [*a.values(), *b.values()]:
            e = case["evidence"]
            e["map"] = expected_move.build({**e["map"]["inputs"], "later_prices": [6175]})
        put(self.one, a)
        put(self.two, b)
        with self.assertRaisesRegex(ValueError, "original map inputs"):
            await series.register(self.root)

    async def test_future_confluence_observation(self):
        from gex_terminal import confluence, expected_move, study_presets
        prefix = study_presets.build(study_presets.example("2026-09-04"))
        cutoff = prefix["result"]["cutoff"]
        d = await confluence.example()
        d["map"] = expected_move.build({**d["map"]["inputs"], "projection":
            expected_move.projection_input("ESU26", cutoff, prefix["result"]["spot"], 5970)})
        d["observations"][0]["as_of"] = "2026-09-04T19:59:59Z"
        evidence = {"map": d["map"], "confluence": await confluence.build(d)}
        with self.assertRaisesRegex(ValueError, "future observation"):
            await series.validate_evidence({"preset": prefix, "evidence": evidence}, "synthetic")

"""Saved ES and NQ Level Watchlist gates, candidate attribution, scores, and portable receipts."""

import asyncio
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from aiohttp import ClientSession

from gex_terminal import wind_tunnel_level_watchlist as levels
from gex_terminal.wind_tunnel_cli import parser, run
from gex_terminal.wind_tunnel_saved_replay import SavedReplay
from gex_terminal.wind_tunnel_server import ReceiptError, assemble_receipt, reproduce_receipt, start_server
from tests.test_wind_tunnel_blind_review import reproduce_with_captures
from tests.test_wind_tunnel_decision_brief import events
from tests.test_wind_tunnel_saved_investigation import write_saved_flip_fixture


def two_walls(prices, *, spot=None, symbol="ES"):
    data = events(prices, symbol=symbol)
    lower = int(data[0]["price"]) - 1
    if spot is not None:
        data[0]["price"] = spot
    data[1].update(strike=lower, contract_id=f"put-{lower}")
    return data


class LevelWatchlistTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    async def watchlist(self, data, *, sequence=None, symbol="ES"):
        source = Path(tempfile.mkdtemp(dir=self.directory))
        path, _ = await write_saved_flip_fixture(source, data, symbol=symbol)
        return self.open(path, sequence, symbol)

    def open(self, path, sequence=None, symbol="ES"):
        replay = SavedReplay(path, symbol=symbol)
        self.addCleanup(replay.close)
        return levels.LevelWatchlist(replay, sequence)

    async def window(self, **selection):
        runner, launch = await start_server(self.directory / "receipts", port=0, **selection)
        self.addAsyncCleanup(runner.cleanup)
        origin, token = launch.split("/#cap=")
        return await self.enterAsyncContext(ClientSession(base_url=origin, headers={"X-GEX-Capability": token}))

    async def test_cutoff_projections_locked_order_and_incomplete_coverage(self):
        study = await self.watchlist(two_walls([(1, 4999), (1801, 6000)]))
        with patch.object(levels.brief, "observe_prices", side_effect=AssertionError("early observation")):
            before = await study.status()
            self.assertEqual(before["candidates"], [{"level": 5000, "distance_ticks": 0}, {"level": 4999, "distance_ticks": -4}])
            with self.assertRaisesRegex(ValueError, "Lock the distance"):
                await study.pick(4999, final=True)
            for invalid in (None, True, "4999", 0, [4999, 5000]):
                with self.assertRaises(ValueError):
                    await study.pick(invalid)
            evidence = await study.pick(5000)
            self.assertEqual(evidence, await study.pick(5000))
            self.assertNotIn("outcome", evidence)
            self.assertNotIn("price_path", json.dumps(evidence))
            at_spot, lower = evidence["candidates"]
            self.assertEqual((at_spot["roles"], at_spot["without_update_roles"]), (["gamma", "call"], []))
            self.assertEqual(lower["without_update_roles"], ["gamma", "put"])
            self.assertGreater(at_spot["drivers"][0]["delta_gex"], 0)
            self.assertEqual(lower["drivers"][0]["contract_id"], "put-4999")
            self.assertLess(lower["drivers"][0]["net_gex"], 0)
            with self.assertRaisesRegex(ValueError, "already locked"):
                await study.pick(4999)
        actual = (await study.pick(4999, final=True))["outcome"]
        self.assertEqual([w["actual"] for w in actual["walls"]], [None, "tests"])
        self.assertEqual(actual["walls"][1]["first_test"]["sequence"], 3)
        self.assertEqual((actual["watch_score"], actual["closest_score"], actual["delta_vs_closest"]), (1, None, None))
        with self.assertRaisesRegex(ValueError, "already locked"):
            await study.pick(5000, final=True)

    async def test_closest_ties_merged_strikes_and_lost_test(self):
        data = two_walls([(t, 4999) for t in range(300, 1801, 300)], spot=4999.5)
        study = await self.watchlist(data, sequence=2)
        await study.pick(4999)
        result = (await study.pick(5000, final=True))["outcome"]
        self.assertEqual((result["closest_level"], result["distance_score"], result["delta_vs_closest"]), (4999, 1, -1))
        single = await self.watchlist(events([(30, 5000.25)]))
        candidates = (await single.pick(5000))["candidates"]
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["roles"], ["gamma", "call", "put"])
        self.assertEqual((await single.pick(5000, final=True))["outcome"]["delta_vs_closest"], 0)
        with self.assertRaisesRegex(ValueError, "priced net-GEX flip"):
            await self.open(study.replay.path, 1).status()

    async def test_failed_reveal_retries_only_the_original_watch(self):
        study = await self.watchlist(two_walls([(30, 5000)]))
        await study.pick(4999)
        with patch.object(levels.brief, "observe_prices", side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                await study.pick(5000, final=True)
        locked = await study.status()
        self.assertEqual(locked["stage"], "locked")
        self.assertNotIn("outcome", locked)
        with self.assertRaisesRegex(ValueError, "already locked"):
            await study.pick(4999, final=True)
        revealed = await study.pick(5000, final=True)
        self.assertEqual(revealed["watch_pick"], locked["watch_pick"])
        self.assertEqual(revealed["outcome"]["watch_score"], 1)

    async def test_es_receipt_workflow(self):
        await self.check_receipt_workflow("ES", 5000)

    async def test_nq_receipt_workflow(self):
        await self.check_receipt_workflow("NQ", 20000)

    async def check_receipt_workflow(self, symbol, spot):
        lower = spot - 1
        data = two_walls([(t, lower + .25) for t in range(300, 1801, 300)], symbol=symbol)
        study = await self.watchlist(data, symbol=symbol, sequence=2)
        base = "/api/level-watchlist"
        async def post(client, route, body, expected=200):
            async with client.post(base + route, json=body) as response:
                result = await response.json()
                self.assertEqual(response.status, expected, result)
                return result

        client = await self.window(level_watchlist=study)
        async with client.get("/") as response:
            html = await response.text()
            self.assertIn(f"<h1>{symbol} Level Watchlist</h1>", html)
            self.assertIn(f"Observed {symbol} price path", html)
        with patch.object(levels.brief, "observe_prices", side_effect=AssertionError("early reveal")):
            async with client.get(base) as response:
                blind = await response.json()
            self.assertEqual((blind["symbol"], blind["stage"], blind["underlying_contract_id"]), (symbol, "distance", f"{symbol}Z6"))
            self.assertEqual(blind["candidates"], [{"level": spot, "distance_ticks": 0}, {"level": lower, "distance_ticks": -4}])
            self.assertNotIn("outcome", blind)
            await post(client, "/save", {"name": "too soon"}, 400)
            await post(client, "/watch", {"level": lower}, 400)
            drivers = await post(client, "/distance", {"level": spot})
            self.assertNotIn("outcome", drivers)
            at_spot = drivers["candidates"][0]
            self.assertEqual(at_spot["drivers"][0]["contract_id"], f"call-{spot}")
            self.assertEqual(at_spot["without_update_roles"], [])
            await post(client, "/distance", {"level": lower}, 400)
        scored = await post(client, "/watch", {"level": lower})
        self.assertEqual(scored["outcome"]["closest_level"], spot)
        self.assertEqual(scored["outcome"]["walls"][1]["first_test"]["price"], lower + .25)
        self.assertEqual(scored["outcome"]["delta_vs_closest"], 1)
        self.assertEqual(await post(client, "/watch", {"level": lower}), scored)
        await post(client, "/watch", {"level": spot}, 400)
        saved = await post(client, "/save", {"name": "Gained test"})
        receipt_id = saved["receipt_sha256"]
        async with client.get(base + "/receipts/" + receipt_id + "/export") as response:
            self.assertEqual(response.status, 200)
            self.assertIn(f'"{symbol.lower()}-level-watchlist.json"', response.headers["Content-Disposition"])
            artifact = await response.read()

        fresh = await self.window(level_watchlist=self.open(study.replay.path, symbol=symbol))
        async with fresh.get(base + "/receipts") as response:
            self.assertEqual(set((await response.json())[0]), {"id", "created_at"})
        async with fresh.get(base + "/receipts/" + receipt_id + "/export") as response:
            self.assertEqual(response.status, 400)
        self.assertEqual(await post(fresh, "/reopen", {"id": receipt_id}), saved)

        other = await self.watchlist(two_walls([(100, spot)], symbol=symbol), symbol=symbol)
        other_client = await self.window(level_watchlist=other)
        await post(other_client, "/reopen", {"id": receipt_id}, 400)
        self.assertEqual((await other.status())["stage"], "distance")
        with self.assertRaises(ReceiptError):
            await reproduce_receipt(json.loads(artifact), saved_replay=other.replay)
        path = self.directory / "receipt.json"
        path.write_bytes(artifact)
        verified = await reproduce_with_captures(path, [(symbol, study.replay.path)])
        self.assertEqual(verified.returncode, 0, verified.stderr)
        self.assertEqual(json.loads(verified.stdout)["status"], "verified")
        wrong_symbol = "NQ" if symbol == "ES" else "ES"
        rejected = await reproduce_with_captures(path, [(wrong_symbol, study.replay.path)])
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn(f"--saved-{symbol.lower()}-capture", rejected.stderr)
        altered = deepcopy(study.result)
        altered["outcome"]["watch_score"] = 0
        receipt = assemble_receipt("Altered score", levels.OPERATION, altered)
        self.assertEqual((await reproduce_receipt(receipt, saved_replay=study.replay))["status"], "mismatch")

    async def test_cli_requires_one_or_two_distinct_captures(self):
        for flags in ([],
                      ["--saved-nq-capture", "a", "--saved-nq-capture", "b", "--saved-es-capture", "c"]):
            with self.assertRaisesRegex(ReceiptError, "one or two saved captures"):
                await run(parser().parse_args(["serve", "--level-watchlist", *flags]))
        with self.assertRaisesRegex(ReceiptError, "different"):
            await run(parser().parse_args(["serve", "--level-watchlist", "--saved-es-capture", "same",
                                           "--saved-nq-capture", "same"]))

    async def test_cli_binds_selected_flips_to_their_market(self):
        args = parser().parse_args(["serve", "--level-watchlist", "--saved-nq-capture", "nq",
                                    "--saved-es-capture", "es", "--flip-sequence", "71",
                                    "--comparison-flip-sequence", "168"])
        with patch("gex_terminal.wind_tunnel_cli.serve_window") as serve:
            self.assertEqual(await run(args), 0)
        watchlists = serve.await_args.kwargs["level_watchlists"]
        for symbol, sequence in (("ES", 71), ("NQ", 168)):
            item = watchlists[symbol]
            self.assertEqual((item.replay.path.name, item.replay.symbol, item.sequence), (symbol.lower(), symbol, sequence))

    async def test_two_markets_reveal_and_restore_independently(self):
        studies = {}
        for symbol, future in (("ES", 4999), ("NQ", 20000)):
            data = two_walls([(t, future) for t in range(300, 1801, 300)], symbol=symbol)
            studies[symbol] = await self.watchlist(data, symbol=symbol)
        client = await self.window(level_watchlists=studies)
        base = "/api/level-watchlist"

        async def api(symbol, route="", body=None, expected=200, window=client):
            url = base + route + "?symbol=" + symbol
            request = window.get(url) if body is None else window.post(url, json=body)
            async with request as response:
                data = await response.json()
                self.assertEqual(response.status, expected, data)
                return data

        for query in ("", "?symbol=YM", "?symbol=ES&symbol=NQ", "?market=ES"):
            async with client.get(base + query) as response:
                self.assertEqual(response.status, 400)
        for symbol, price in (("ES", 5000), ("NQ", 20000)):
            state = await api(symbol)
            self.assertEqual(state["stage"], "distance")
            self.assertNotIn("outcome", state)
            await api(symbol, "/distance", {"level": price})

        # Hold an ES reveal open while NQ loads. Its driver view must remain available and blind.
        started, release = asyncio.Event(), asyncio.Event()
        score = levels.score
        async def delayed(*args):
            started.set()
            await release.wait()
            return await score(*args)
        with patch.object(levels, "score", delayed):
            pending = asyncio.create_task(api("ES", "/watch", {"level": 4999}))
            try:
                await asyncio.wait_for(started.wait(), 5)
                nq = await api("NQ")
                self.assertEqual(nq["distance_pick"]["level"], 20000)
                self.assertEqual(nq["candidates"][0]["drivers"][0]["contract_id"], "call-20000")
                self.assertNotIn("outcome", nq)
                await api("ES", expected=429)
            finally:
                release.set()
                await pending

        es = await api("ES", "/save", {"name": "ES only"})
        es_id = es["receipt_sha256"]
        self.assertEqual(es["outcome"]["delta_vs_closest"], 1)
        self.assertEqual(await api("NQ", "/receipts"), [])
        await api("NQ", "/reopen", {"id": es_id}, 400)
        self.assertEqual(await api("NQ"), nq)
        await api("NQ", "/watch", {"level": 19999})
        nq = await api("NQ", "/save", {"name": "NQ only"})
        self.assertEqual(nq["outcome"]["delta_vs_closest"], -1)
        self.assertNotEqual(es["capture_sha256"], nq["capture_sha256"])

        fresh = await self.window(level_watchlists={s: self.open(w.replay.path, symbol=s) for s, w in studies.items()})
        for state, other in ((es, nq), (nq, es)):
            symbol, receipt_id = state["symbol"], state["receipt_sha256"]
            rows = await api(symbol, "/receipts", window=fresh)
            self.assertEqual([row["id"] for row in rows], [receipt_id])
            self.assertNotIn("name", rows[0])
            self.assertEqual((await api(symbol, window=fresh))["stage"], "distance")
            await api(symbol, "/reopen", {"id": other["receipt_sha256"]}, 400, fresh)
            self.assertEqual(await api(symbol, "/reopen", {"id": receipt_id}, window=fresh), state)
            await api(symbol, "/receipts/" + other["receipt_sha256"] + "/export", expected=400, window=fresh)
            exported = await api(symbol, "/receipts/" + receipt_id + "/export", window=fresh)
            self.assertEqual(exported["result"]["outcome"], state["outcome"])

    async def test_comparison_reopens_both_verified_watches_atomically(self):
        studies = {}
        for symbol, price in (("ES", 4999), ("NQ", 20000)):
            studies[symbol] = await self.watchlist(two_walls([(t, price) for t in range(300, 1801, 300)],
                                                             symbol=symbol), symbol=symbol)
        async def fresh():
            return await self.window(level_watchlists={s: self.open(w.replay.path, symbol=s) for s, w in studies.items()})

        async def api(window, suffix, body=None, expected=200):
            url = "/api/level-watchlist" + suffix
            request = window.get(url) if body is None else window.post(url, json=body)
            async with request as response:
                data = await response.json()
                self.assertEqual(response.status, expected, data)
                return data

        client = await self.window(level_watchlists=studies)
        pair = "/comparison"
        await api(client, pair + "?symbol=ES", expected=400)
        for symbol, level in (("ES", 5000), ("NQ", 20000)):
            data = await api(client, "/distance?symbol=" + symbol, {"level": level})
            self.assertTrue(all(wall["drivers"] for wall in data["candidates"]))
            self.assertNotIn("outcome", data)
        es = await api(client, "/watch?symbol=ES", {"level": 4999})
        await api(client, pair + "/save", {"name": "too soon"}, 400)
        self.assertNotIn("outcome", await api(client, "?symbol=NQ"))
        nq = await api(client, "/watch?symbol=NQ", {"level": 19999})
        self.assertEqual([w["outcome"]["delta_vs_closest"] for w in (es, nq)], [1, -1])
        saved = await api(client, pair + "/save", {"name": "ES gained and NQ lost"})
        self.assertEqual(saved, await api(client, pair + "/save", {"name": "retry"}))
        receipt_id = saved["id"]
        export = pair + "/receipts/" + receipt_id + "/export"
        artifact = await api(client, export)
        for side, state in (("es", es), ("nq", nq)):
            self.assertEqual(artifact["result"][side]["outcome"], state["outcome"])
            self.assertEqual(artifact["request"][side]["capture_sha256"], state["capture_sha256"])

        opened = await fresh()
        rows = (await api(opened, pair))["receipts"]
        self.assertEqual([row["id"] for row in rows], [receipt_id])
        self.assertNotIn("name", rows[0])
        await api(opened, export, expected=400)
        await api(opened, "/receipts/" + receipt_id + "/export?symbol=ES", expected=400)
        restored = await api(opened, pair + "/reopen", {"id": receipt_id})
        self.assertEqual(restored, {"id": receipt_id, "watchlists": {"ES": es, "NQ": nq}})
        self.assertEqual(await api(opened, export), artifact)

        locked = await fresh()
        await api(locked, "/distance?symbol=NQ", {"level": 19999})
        await api(locked, pair + "/reopen", {"id": receipt_id}, 400)
        self.assertEqual((await api(locked, "?symbol=ES"))["stage"], "distance")
        self.assertEqual((await api(locked, "?symbol=NQ"))["stage"], "drivers")

        replacement = await self.watchlist(two_walls([(300, 20001)], symbol="NQ"), symbol="NQ")
        wrong = await self.window(level_watchlists={"ES": self.open(studies["ES"].replay.path), "NQ": replacement})
        self.assertEqual((await api(wrong, pair))["receipts"], [])
        await api(wrong, pair + "/reopen", {"id": receipt_id}, 400)
        self.assertEqual((await api(wrong, "?symbol=ES"))["stage"], "distance")

        path = self.directory / "comparison.json"
        path.write_text(json.dumps(artifact))
        inputs = [(s, w.replay.path) for s, w in studies.items()]
        verified = await reproduce_with_captures(path, list(reversed(inputs)))
        self.assertEqual(verified.returncode, 0, verified.stderr)
        self.assertEqual(json.loads(verified.stdout)["status"], "verified")
        for invalid in (inputs[:1], [inputs[0], ("NQ", replacement.replay.path)]):
            self.assertNotEqual((await reproduce_with_captures(path, invalid)).returncode, 0)

        altered = deepcopy(artifact["result"])
        altered["nq"]["outcome"]["watch_score"] = 1
        altered_receipt = assemble_receipt("altered", artifact["kind"], altered)
        replays = {s: w.replay for s, w in studies.items()}
        self.assertEqual((await reproduce_receipt(altered_receipt, comparison_replays=replays))["status"], "mismatch")

    async def test_same_market_comparisons_follow_captures_in_either_order(self):
        async def call(client, path, body=None, expected=200):
            url = "/api/level-watchlist" + path
            response = await (client.get(url) if body is None else client.post(url, json=body))
            async with response:
                data = await response.json()
                self.assertEqual(response.status, expected, data)
                return data

        for symbol, spot in (("ES", 5000), ("NQ", 20000)):
            with self.subTest(symbol=symbol):
                def tape(price):
                    return two_walls([(t, price) for t in range(300, 1801, 300)], symbol=symbol)

                a = await self.watchlist(tape(spot - 1), symbol=symbol)
                other = tape(spot)
                other[1]["contract_id"] = f"second-put-{spot - 1}"
                b = await self.watchlist(other, symbol=symbol)
                flag = f"--saved-{symbol.lower()}-capture"
                flags = ["serve", "--level-watchlist", flag, str(a.replay.path), flag]
                copied = self.directory / f"copy-{symbol}.jsonl"
                copied.write_bytes(a.replay.path.read_bytes())
                with self.assertRaisesRegex(ReceiptError, "different"):
                    await run(parser().parse_args([*flags, str(copied)]))
                with patch("gex_terminal.wind_tunnel_cli.serve_window") as serve:
                    await run(parser().parse_args([*flags, str(b.replay.path), "--flip-sequence", "2",
                                                   "--comparison-flip-sequence", "3"]))
                launched = serve.await_args.kwargs["level_watchlists"]
                self.assertEqual([(k, w.replay.path, w.sequence) for k, w in launched.items()],
                                 [("left", a.replay.path, 2), ("right", b.replay.path, 3)])

                client = await self.window(level_watchlists={"left": a, "right": b})
                await call(client, "?symbol=" + symbol, expected=400)
                for side in ("left", "right"):
                    evidence = await call(client, "/distance?session=" + side, {"level": spot})
                    self.assertTrue(all(wall["drivers"] for wall in evidence["candidates"]))
                    expected_put = f"put-{spot - 1}" if side == "left" else f"second-put-{spot - 1}"
                    self.assertEqual(evidence["candidates"][1]["drivers"][0]["contract_id"], expected_put)
                    self.assertNotIn("outcome", evidence)
                left = await call(client, "/watch?session=left", {"level": spot - 1})
                self.assertNotIn("outcome", await call(client, "?session=right"))
                await call(client, "/comparison/save", {"name": "early"}, 400)
                right = await call(client, "/watch?session=right", {"level": spot - 1})
                self.assertEqual([w["outcome"]["delta_vs_closest"] for w in (left, right)], [1, -1])
                saved = await call(client, "/comparison/save", {"name": "One paired read"})
                export = "/comparison/receipts/" + saved["id"] + "/export"
                artifact = await call(client, export)
                path = self.directory / f"{symbol}-comparison.json"
                path.write_text(json.dumps(artifact))

                def reversed_pair():
                    return {"left": self.open(b.replay.path, symbol=symbol), "right": self.open(a.replay.path, symbol=symbol)}
                fresh = await self.window(level_watchlists=reversed_pair())
                rows = (await call(fresh, "/comparison"))["receipts"]
                self.assertEqual([r["id"] for r in rows], [saved["id"]])
                self.assertNotIn("name", rows[0])
                await call(fresh, export, expected=400)
                restored = await call(fresh, "/comparison/reopen", saved)
                self.assertEqual(restored["watchlists"], {"left": right, "right": left})
                self.assertEqual(await call(fresh, export), artifact)
                busy = await self.window(level_watchlists=reversed_pair())
                await call(busy, "/distance?session=right", {"level": spot - 1})
                await call(busy, "/comparison/reopen", saved, 400)
                self.assertEqual((await call(busy, "?session=left"))["stage"], "distance")
                result = await reproduce_with_captures(path, [(symbol, b.replay.path), (symbol, a.replay.path)])
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["status"], "verified")
                wrong = await reproduce_with_captures(path, [(symbol, a.replay.path), (symbol, copied)])
                self.assertNotEqual(wrong.returncode, 0)

    async def test_nq_flag_checks_capture_market(self):
        es = await self.watchlist(two_walls([(30, 5000)]))
        with self.assertRaisesRegex(ValueError, "saved NQ capture"):
            await self.open(es.replay.path, symbol="NQ").status()

    async def test_es_only_build_identity_reproduces_exclusively_for_es(self):
        old_build = levels.calculation_identity()
        old_build["implementation"]["wind_tunnel_level_watchlist.py"] = "430fc429202189731fc6d1aab2641efc6873f5fb134b601c0d32ad641357c42e"
        for symbol, spot in (("ES", 5000), ("NQ", 20000)):
            with self.subTest(symbol=symbol):
                study = await self.watchlist(two_walls([(30, spot)], symbol=symbol), symbol=symbol)
                await study.pick(spot)
                with patch.object(levels, "calculation_identity", return_value=old_build):
                    await study.pick(spot, final=True)
                receipt = assemble_receipt("Previous build", levels.OPERATION, study.result)
                if symbol == "ES":
                    verified = await reproduce_receipt(receipt, saved_replay=study.replay)
                    self.assertEqual(verified["status"], "verified")
                else:
                    with self.assertRaisesRegex(ReceiptError, "calculation identity"):
                        await reproduce_receipt(receipt, saved_replay=study.replay)

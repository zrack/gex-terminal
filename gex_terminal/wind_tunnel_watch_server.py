"""Local browser interface for the saved-session Watch/Pass scorecard."""

import asyncio
from importlib.resources import files
import secrets

from aiohttp import web

from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_server import (
    MAX_JSON_BYTES, ORIGIN_KEY, TOKEN_KEY, ReceiptError, ReceiptStore, assemble_receipt,
    canonical_bytes, read_body, reproduce_receipt, run_bounded, security_boundary,
)
from . import wind_tunnel_scorecard_comparison, wind_tunnel_scorecard_sets
from . import wind_tunnel_two_pass as two_pass
from .wind_tunnel_watch_scorecard import OPERATION, WatchScorecard
from .wind_tunnel_decision_brief import MARKETS


def create_watch_app(workspace, *, origin, study=None, studies=None):
    if (study is None) == (studies is None):
        raise ValueError("Supply a single scorecard or market-bound scorecards.")
    studies = {study.symbol: study} if study is not None else dict(studies)
    set_pair = studies.keys() == set(wind_tunnel_scorecard_sets.SIDES)
    side_keys = wind_tunnel_scorecard_sets.SIDES if set_pair else MARKETS
    comparison = wind_tunnel_scorecard_sets if set_pair else wind_tunnel_scorecard_comparison
    selector = "set" if set_pair else "symbol"
    if not studies or any(not isinstance(item, WatchScorecard) or (not set_pair and key != item.symbol)
                          for key, item in studies.items()):
        raise ValueError("Bind each scorecard to its saved ES or NQ captures.")
    modes = {isinstance(item, two_pass.TwoPassScorecard) for item in studies.values()}
    if len(modes) != 1:
        raise ValueError("Choose the same scorecard mode for both markets.")
    if len(studies) == 2 and studies[side_keys[0]].paths.keys() & studies[side_keys[1]].paths.keys():
        raise ReceiptError("Each saved capture must belong to just one scorecard.")
    staged = modes.pop()
    kind = two_pass.OPERATION if staged else OPERATION
    locks = {symbol: asyncio.Lock() for symbol in studies}
    app = web.Application(middlewares=[security_boundary], client_max_size=MAX_JSON_BYTES)
    app[ORIGIN_KEY], app[TOKEN_KEY] = origin, secrets.token_urlsafe(32)
    root = files("gex_terminal").joinpath("wind_tunnel_web")
    assets = {"/": ("watch.html", "text/html")}
    for name in ("app.css", "watch.css", "contributions.css", "watch.js", "contributions.js", "vendor/plotly.min.js"):
        assets["/static/" + name] = (name, "text/css" if name.endswith(".css") else "text/javascript")

    async def asset(request):
        name, mime = assets[request.path]
        data = root.joinpath(name).read_bytes()
        if request.path == "/":
            options = []
            for key in side_keys:
                if key in studies:
                    label = f"Set {key.upper()} · {studies[key].symbol}" if set_pair else key
                    options.append(f'<option value="{key}">{label}</option>')
            data = (data.replace(b"{{market_options}}", "".join(options).encode()).replace(b"{{mode}}", kind.encode())
                    .replace(b"{{selector}}", selector.encode()))
        return web.Response(body=data, content_type=mime)

    def selected(request):
        if not request.query and len(studies) == 1:
            return next(iter(studies))
        keys = request.query.getall(selector, [])
        if set(request.query) != {selector} or len(keys) != 1 or keys[0] not in studies:
            raise ReceiptError("Select one saved scorecard.")
        return keys[0]

    def matches_selection(study, selection):
        if study.study_id and study.result is None:
            return False
        ids = selection.get("sequences")
        if selection.get("symbol") != study.symbol or not isinstance(ids, dict) or not ids.keys() <= study.paths.keys():
            return False
        if study.study_id and (ids.keys() != study.cases.keys() or selection.get("budget") != study.budget):
            return False
        return not study.request or study.request == selection

    def matches(study, receipt):
        return receipt["kind"] == kind and matches_selection(study, receipt["request"])

    def view(study):
        state = study.status()
        state["receipts"] = [{"id": r["id"], "created_at": r["created_at"]} for r in store.list(matches=lambda receipt: matches(study, receipt))]
        return state

    async def start(study, body):
        if set(body) != {"captures", "budget"}:
            raise ReceiptError("Choose the captures and watch budget.")
        await study.start(body["captures"], body["budget"])

    async def first_read(study, body):
        if set(body) != {"study_id", "calls"}:
            raise ReceiptError("Submit all distance-only calls for the frozen study.")
        study.lock_first(body["study_id"], body["calls"])

    async def submit(study, body):
        if staged:
            if set(body) != {"study_id", "calls", "first_sha256", "pairs"}:
                raise ReceiptError("Submit the evidence read with its first commitment and Watch swaps.")
            await study.submit(**body)
            return
        if set(body) != {"study_id", "calls"}:
            raise ReceiptError("Submit all calls for the frozen study.")
        await study.submit(body["study_id"], body["calls"])

    async def save(study, body):
        if set(body) != {"name"} or study.result is None:
            raise ReceiptError("Reveal the entire scorecard before saving.")
        if study.receipt_id is None:
            receipt = store.save(assemble_receipt(body["name"], kind, study.result))
            study.receipt_id = receipt["receipt_sha256"]

    async def reopen(study, body):
        if set(body) != {"id"} or not isinstance(body["id"], str):
            raise ReceiptError("Choose a saved scorecard receipt.")
        receipt = store.load(body["id"])
        if not matches(study, receipt):
            raise ReceiptError("Choose a scorecard with the matching captures, budget and commitment.")
        request = receipt["request"]
        paths = {key: study.paths[key] for key in request["sequences"]}
        verified = await reproduce_receipt(receipt, study_captures=paths)
        if verified["status"] != "verified":
            raise ReceiptError("The saved scorecard did not reproduce exactly.")
        result = verified["result"]
        study.restore(result, receipt["receipt_sha256"])

    def endpoint(action=None):
        async def handler(request):
            key = selected(request)
            study = studies[key]

            async def run():
                try:
                    if action:
                        await action(study, await read_body(request))
                    return view(study)
                except BlindReviewError as exc:
                    raise ReceiptError(str(exc)) from exc
            return await run_bounded(request, run, kind=kind, locks=(locks[key],))
        return handler

    async def export(request):
        study = studies[selected(request)]
        receipt_id = request.match_info["id"]
        if receipt_id != study.receipt_id or study.result is None:
            raise ReceiptError("Save or reopen the committed scorecard before exporting.")
        return web.Response(body=canonical_bytes(store.load(receipt_id)), content_type="application/json",
                            headers={"Content-Disposition": f'attachment; filename="{study.symbol.lower()}-{kind}-{receipt_id[:12]}.json"'})

    comparison_id = None

    def matches_comparison(receipt):
        if receipt["kind"] != comparison.OPERATION or receipt["request"].get("mode") != kind:
            return False
        try:
            children = comparison.selections(receipt["request"])
        except BlindReviewError:
            return False
        return all(matches_selection(studies[symbol], child) for symbol, child in children.items())

    def comparison_status():
        return {
            "ready": all(study.result is not None for study in studies.values()),
            "receipt_id": comparison_id,
            "receipts": [{"id": row["id"], "created_at": row["created_at"]}
                         for row in store.list(matches=matches_comparison)],
        }

    async def comparison_inventory(request):
        return web.json_response(comparison_status())

    async def save_comparison(request):
        nonlocal comparison_id
        body = await read_body(request)
        if set(body) != {"name"} or any(study.result is None for study in studies.values()):
            raise ReceiptError("Reveal both scorecards before saving the comparison.")
        if comparison_id is None:
            left, right = side_keys
            result = comparison.assemble_result(kind, studies[left].result, studies[right].result)
            receipt = store.save(assemble_receipt(body["name"], comparison.OPERATION, result))
            comparison_id = receipt["receipt_sha256"]
        return comparison_status()

    async def reopen_comparison(request):
        nonlocal comparison_id
        body = await read_body(request)
        if set(body) != {"id"} or not isinstance(body["id"], str):
            raise ReceiptError("Choose a saved scorecard comparison.")
        receipt = store.load(body["id"])
        if not matches_comparison(receipt):
            raise ReceiptError("Choose a comparison matching both sets of captures and committed reads.")
        sources = {symbol: {key: study.paths[key] for key in receipt["request"][symbol.lower()]["sequences"]}
                   for symbol, study in studies.items()}
        verified = await reproduce_receipt(receipt, study_captures=sources)
        if verified["status"] != "verified":
            raise ReceiptError("The two scorecards did not reproduce exactly.")
        for symbol, study in studies.items():
            child = verified["result"][symbol.lower()]
            individual_id = study.receipt_id if study.result == child else None
            study.restore(child, individual_id)
        comparison_id = receipt["receipt_sha256"]
        panels = {key: view(study) for key, study in studies.items()}
        return {**comparison_status(), ("sets" if set_pair else "markets"): panels}

    def paired(action):
        async def handler(request):
            async def run():
                try:
                    return await action(request)
                except BlindReviewError as exc:
                    raise ReceiptError(str(exc)) from exc
            return await run_bounded(request, run, kind=comparison.OPERATION, locks=tuple(locks.values()))
        return handler

    async def export_comparison(request):
        if not comparison_id or request.match_info["id"] != comparison_id:
            raise ReceiptError("Save or reopen this comparison before exporting it.")
        prefix = "set-a-b" if set_pair else "es-nq"
        return web.Response(body=canonical_bytes(store.load(comparison_id)), content_type="application/json",
                            headers={"Content-Disposition": f'attachment; filename="{prefix}-{kind}-{comparison_id[:12]}.json"'})

    async def cleanup(_):
        store.close()

    app.on_cleanup.append(cleanup)
    for path in assets:
        app.router.add_get(path, asset)
    base = "/api/watch-scorecard"
    if staged:
        app.router.add_post(base + "/first-read", endpoint(first_read))
    app.router.add_get(base, endpoint())
    for path, action in (("start", start), ("submit", submit), ("save", save), ("reopen", reopen)):
        app.router.add_post(f"{base}/{path}", endpoint(action))
    app.router.add_get(base + "/receipts/{id}/export", export)
    if len(studies) == 2:
        pair = base + "/comparison"
        app.router.add_get(pair, comparison_inventory)
        app.router.add_post(pair + "/save", paired(save_comparison))
        app.router.add_post(pair + "/reopen", paired(reopen_comparison))
        app.router.add_get(pair + "/receipts/{id}/export", export_comparison)
    store = ReceiptStore(workspace)
    return app

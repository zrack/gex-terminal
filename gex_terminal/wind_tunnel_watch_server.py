"""Local browser interface for the saved ES Watch/Pass scorecard."""

import asyncio
from importlib.resources import files
import secrets

from aiohttp import web

from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_server import (
    LOCK_KEY, MAX_JSON_BYTES, ORIGIN_KEY, TOKEN_KEY, ReceiptError, ReceiptStore, assemble_receipt,
    canonical_bytes, read_body, reproduce_receipt, run_bounded, security_boundary,
)
from . import wind_tunnel_two_pass as two_pass
from .wind_tunnel_watch_scorecard import OPERATION


def create_watch_app(workspace, *, origin, study):
    app = web.Application(middlewares=[security_boundary], client_max_size=MAX_JSON_BYTES)
    app[ORIGIN_KEY], app[TOKEN_KEY], app[LOCK_KEY] = origin, secrets.token_urlsafe(32), asyncio.Lock()
    store = ReceiptStore(workspace)
    staged = isinstance(study, two_pass.TwoPassScorecard)
    kind = two_pass.OPERATION if staged else OPERATION
    root = files("gex_terminal").joinpath("wind_tunnel_web")
    assets = {"/": ("watch.html", "text/html")}
    for name in ("app.css", "watch.css", "contributions.css", "watch.js", "contributions.js", "vendor/plotly.min.js"):
        assets["/static/" + name] = (name, "text/css" if name.endswith(".css") else "text/javascript")

    async def asset(request):
        name, mime = assets[request.path]
        return web.Response(body=root.joinpath(name).read_bytes(), content_type=mime)

    def matches(receipt):
        if receipt["kind"] != kind or (staged and study.study_id and study.result is None):
            return False
        selection = receipt["request"]
        ids = selection.get("sequences")
        if not isinstance(ids, dict) or not ids.keys() <= study.paths.keys():
            return False
        if study.study_id and (ids.keys() != study.cases.keys() or selection.get("budget") != study.budget):
            return False
        return not study.request or study.request == selection

    def view():
        state = study.status()
        state["receipts"] = [{"id": r["id"], "created_at": r["created_at"]} for r in store.list(matches=matches)]
        return state

    async def start(body):
        if set(body) != {"captures", "budget"}:
            raise ReceiptError("Choose the captures and watch budget.")
        await study.start(body["captures"], body["budget"])

    async def first_read(body):
        if set(body) != {"study_id", "calls"}:
            raise ReceiptError("Submit all distance-only calls for the frozen study.")
        study.lock_first(body["study_id"], body["calls"])

    async def submit(body):
        if staged:
            if set(body) != {"study_id", "calls", "first_sha256", "pairs"}:
                raise ReceiptError("Submit the evidence read with its first commitment and Watch swaps.")
            await study.submit(**body)
            return
        if set(body) != {"study_id", "calls"}:
            raise ReceiptError("Submit all calls for the frozen study.")
        await study.submit(body["study_id"], body["calls"])

    async def save(body):
        if set(body) != {"name"} or study.result is None:
            raise ReceiptError("Reveal the entire scorecard before saving.")
        if study.receipt_id is None:
            receipt = store.save(assemble_receipt(body["name"], kind, study.result))
            study.receipt_id = receipt["receipt_sha256"]

    async def reopen(body):
        if set(body) != {"id"} or not isinstance(body["id"], str):
            raise ReceiptError("Choose a saved scorecard receipt.")
        receipt = store.load(body["id"])
        if not matches(receipt):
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
            async def run():
                try:
                    if action:
                        await action(await read_body(request))
                    return view()
                except BlindReviewError as exc:
                    raise ReceiptError(str(exc)) from exc
            return await run_bounded(request, run, kind=kind)
        return handler

    async def export(request):
        receipt_id = request.match_info["id"]
        if receipt_id != study.receipt_id or study.result is None:
            raise ReceiptError("Save or reopen the committed scorecard before exporting.")
        return web.Response(body=canonical_bytes(store.load(receipt_id)), content_type="application/json",
                            headers={"Content-Disposition": f'attachment; filename="es-{kind}-{receipt_id[:12]}.json"'})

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
    return app

"""Blind browser surface for independently locked saved futures Level Watchlists."""

import asyncio
from importlib.resources import files
import secrets

from aiohttp import web

from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_decision_brief import MARKETS
from .wind_tunnel_level_watchlist import OPERATION
from .wind_tunnel_server import (
    MAX_JSON_BYTES, ORIGIN_KEY, TOKEN_KEY, ReceiptError, ReceiptStore, assemble_receipt,
    canonical_bytes, read_body, reproduce_receipt, run_bounded, security_boundary, validate_name,
)


def create_level_app(workspace, *, origin, watchlist=None, watchlists=None):
    if (watchlist is None) == (watchlists is None):
        raise ReceiptError("Supply a single Level Watchlist or market-bound Watchlists.")
    watchlists = {watchlist.replay.symbol: watchlist} if watchlist is not None else dict(watchlists)
    if not watchlists or any(s not in MARKETS or w.replay.symbol != s for s, w in watchlists.items()):
        raise ReceiptError("Bind each Level Watchlist to its own saved ES or NQ capture.")
    markets = [symbol for symbol in MARKETS if symbol in watchlists]
    locks = {symbol: asyncio.Lock() for symbol in markets}
    app = web.Application(middlewares=[security_boundary], client_max_size=MAX_JSON_BYTES)
    app[ORIGIN_KEY], app[TOKEN_KEY] = origin, secrets.token_urlsafe(32)
    root = files("gex_terminal").joinpath("wind_tunnel_web")
    static = {"/": ("level-watchlist.html", "text/html"), "/static/app.css": ("app.css", "text/css"),
              "/static/level-watchlist.css": ("level-watchlist.css", "text/css"),
              "/static/level-watchlist.js": ("level-watchlist.js", "text/javascript"),
              "/static/vendor/plotly.min.js": ("vendor/plotly.min.js", "text/javascript")}
    assets = {path: (root.joinpath(name).read_bytes(), mime) for path, (name, mime) in static.items()}
    html, mime = assets["/"]
    panel = root.joinpath("level-watchlist-panel.html").read_text(encoding="utf-8")
    panels = "".join(panel.replace("{{symbol}}", symbol) for symbol in markets)
    options = "".join(f'<option value="{symbol}">{symbol}</option>' for symbol in markets)
    assets["/"] = (html.replace(b"{{symbol}}", markets[0].encode()).replace(b"{{panels}}", panels.encode())
                   .replace(b"{{market_options}}", options.encode()), mime)
    store = ReceiptStore(workspace)

    async def asset(request):
        data, mime = assets[request.path]
        return web.Response(body=data, content_type=mime)

    def selected(request):
        if not request.query and len(markets) == 1:
            return markets[0]
        values = request.query.getall("symbol", [])
        if set(request.query) != {"symbol"} or len(values) != 1 or values[0] not in watchlists:
            raise ReceiptError("Select the saved market for this Level Watchlist.")
        return values[0]

    def matches(watchlist, receipt):
        return (receipt["kind"] == OPERATION and receipt["request"].get("sequence") == watchlist.case["sequence"]
                and receipt["request"].get("capture_sha256") == watchlist.case["capture_sha256"])

    async def inventory(watchlist):
        await watchlist.status()
        rows = store.list(matches=lambda receipt: matches(watchlist, receipt))
        fields = ("id", "name", "created_at") if watchlist.result else ("id", "created_at")
        return [{key: row[key] for key in fields} for row in rows]

    async def save(watchlist, name):
        if watchlist.result is None:
            raise ReceiptError("Lock your Watch and reveal the wall tests before saving.")
        name = validate_name(name)
        if watchlist.receipt_id is None:
            receipt = store.save(assemble_receipt(name, OPERATION, watchlist.result))
            watchlist.receipt_id = receipt["receipt_sha256"]
        return await watchlist.status()

    async def reopen(watchlist, receipt_id):
        await watchlist.status()
        if not isinstance(receipt_id, str):
            raise ReceiptError("Choose a saved Level Watchlist receipt.")
        receipt = store.load(receipt_id)
        if not matches(watchlist, receipt):
            raise ReceiptError("Open the original capture and flip for this receipt.")
        selection = receipt["request"]
        for key, pick in (("distance_pick", watchlist.first), ("watch_pick", watchlist.final)):
            if pick is not None and selection.get(key) != pick:
                raise ReceiptError("Open a fresh Level Watchlist to restore a different locked pick.")
        verified = await reproduce_receipt(receipt, saved_replay=watchlist.replay)
        if verified["status"] != "verified":
            raise ReceiptError("This Level Watchlist did not reproduce exactly.")
        result = verified["result"]
        watchlist.case, watchlist.result = result["case"], result
        watchlist.first, watchlist.final = selection["distance_pick"], selection["watch_pick"]
        watchlist.receipt_id = receipt_id
        return await watchlist.status()

    def endpoint(action, field=None):
        async def handle(request):
            symbol = selected(request)
            watchlist = watchlists[symbol]
            async def run():
                if field is None:
                    return await action(watchlist)
                body = await read_body(request)
                if set(body) != {field}:
                    raise ReceiptError(f"Supply only {field} for this action.")
                return await action(watchlist, body[field])
            try:
                return await run_bounded(request, run, kind=OPERATION, locks=(locks[symbol],))
            except BlindReviewError as exc:
                raise ReceiptError(str(exc)) from exc
        return handle

    async def export(request):
        symbol = selected(request)
        watchlist = watchlists[symbol]
        if watchlist.receipt_id is None or request.match_info["id"] != watchlist.receipt_id:
            raise ReceiptError("Save or reopen this Level Watchlist before downloading it.")
        return web.Response(body=canonical_bytes(store.load(watchlist.receipt_id)), content_type="application/json",
                            headers={"Content-Disposition": f'attachment; filename="{symbol.lower()}-level-watchlist.json"'})

    async def cleanup(_):
        store.close()
        for item in watchlists.values():
            item.replay.close()

    for path in assets:
        app.router.add_get(path, asset)
    base = "/api/level-watchlist"
    app.router.add_get(base, endpoint(lambda item: item.status()))
    app.router.add_get(base + "/receipts", endpoint(inventory))
    app.router.add_post(base + "/distance", endpoint(lambda item, level: item.pick(level), "level"))
    app.router.add_post(base + "/watch", endpoint(lambda item, level: item.pick(level, final=True), "level"))
    app.router.add_post(base + "/save", endpoint(save, "name"))
    app.router.add_post(base + "/reopen", endpoint(reopen, "id"))
    app.router.add_get(base + "/receipts/{id}/export", export)
    app.on_cleanup.append(cleanup)
    return app

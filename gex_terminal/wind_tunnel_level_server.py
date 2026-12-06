"""Blind browser surface for independently locked saved futures Level Watchlists."""

import asyncio
from importlib.resources import files
import secrets

from aiohttp import web

from . import wind_tunnel_level_comparison as market_comparison
from . import wind_tunnel_level_session_comparison as session_comparison
from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_decision_brief import MARKETS
from .wind_tunnel_level_watchlist import OPERATION
from .wind_tunnel_sources import saved_capture_digest
from .wind_tunnel_server import (
    MAX_JSON_BYTES, ORIGIN_KEY, TOKEN_KEY, ReceiptError, ReceiptStore, assemble_receipt,
    canonical_bytes, read_body, reproduce_receipt, run_bounded, security_boundary, validate_name,
)


def create_level_app(workspace, *, origin, watchlist=None, watchlists=None):
    if (watchlist is None) == (watchlists is None):
        raise ReceiptError("Supply a single Level Watchlist or market-bound Watchlists.")
    watchlists = {watchlist.replay.symbol: watchlist} if watchlist is not None else dict(watchlists)
    same_market = set(watchlists) == set(session_comparison.SIDES)
    if same_market:
        slots = session_comparison.SIDES
        symbol = watchlists["left"].replay.symbol
        if symbol not in MARKETS or watchlists["right"].replay.symbol != symbol:
            raise ReceiptError("Choose two saved sessions for the same market.")
        for item in watchlists.values():
            if item.replay.capture_sha256 is None:
                item.replay.capture_sha256 = saved_capture_digest(item.replay.path)
        if watchlists["left"].replay.capture_sha256 == watchlists["right"].replay.capture_sha256:
            raise ReceiptError("Choose two different saved captures.")
        labels = {"left": f"Session A · {symbol}", "right": f"Session B · {symbol}"}
        comparison = session_comparison
        pair_label, pair_title = f"{symbol} sessions", f"{symbol} Level Watchlist comparison"
    else:
        if not watchlists or any(s not in MARKETS or w.replay.symbol != s for s, w in watchlists.items()):
            raise ReceiptError("Bind each Level Watchlist to its own saved ES or NQ capture.")
        slots = [s for s in MARKETS if s in watchlists]
        labels = {s: s for s in slots}
        comparison = market_comparison
        pair_label, pair_title = "ES and NQ", "ES and NQ Level Watchlist"
    selector = "session" if same_market else "symbol"
    filename = "-".join(watchlists[slot].replay.symbol.lower() for slot in slots) + "-level-watchlist-comparison.json"
    locks = {slot: asyncio.Lock() for slot in slots}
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
    panels = "".join(panel.replace("{{slot}}", slot).replace("{{symbol}}", watchlists[slot].replay.symbol)
                     .replace("{{label}}", labels[slot]) for slot in slots)
    options = "".join(f'<option value="{slot}">{labels[slot]}</option>' for slot in slots)
    values = {"symbol": labels[slots[0]], "panels": panels, "market_options": options, "selector": selector,
              "picker_label": "Saved session" if same_market else "Saved market",
              "pair_label": pair_label, "pair_title": pair_title, "pair_filename": filename}
    for key, value in values.items():
        html = html.replace(("{{" + key + "}}").encode(), value.encode())
    assets["/"] = (html, mime)
    store = ReceiptStore(workspace)
    comparison_id = None

    async def asset(request):
        data, mime = assets[request.path]
        return web.Response(body=data, content_type=mime)

    def selected(request):
        if not request.query and len(slots) == 1:
            return slots[0]
        values = request.query.getall(selector, [])
        if set(request.query) != {selector} or len(values) != 1 or values[0] not in watchlists:
            raise ReceiptError("Select the saved capture for this Level Watchlist.")
        return values[0]

    def matches(watchlist, selection):
        return (isinstance(selection, dict) and watchlist.case is not None
                and all(selection.get(k) == watchlist.case[k] for k in ("sequence", "capture_sha256")))

    def list_receipts(predicate, revealed):
        fields = ("id", "name", "created_at") if revealed else ("id", "created_at")
        return [{k: row[k] for k in fields} for row in store.list(matches=predicate)]

    async def inventory(watchlist):
        await watchlist.status()
        return list_receipts(lambda r: r["kind"] == OPERATION and matches(watchlist, r["request"]),
                             watchlist.result is not None)

    async def save(watchlist, name):
        if watchlist.result is None:
            raise ReceiptError("Lock your Watch and reveal the wall tests before saving.")
        name = validate_name(name)
        if watchlist.receipt_id is None:
            receipt = store.save(assemble_receipt(name, OPERATION, watchlist.result))
            watchlist.receipt_id = receipt["receipt_sha256"]
        return await watchlist.status()

    def check_picks(watchlist, selection):
        for key, pick in (("distance_pick", watchlist.first), ("watch_pick", watchlist.final)):
            if pick is not None and selection.get(key) != pick:
                raise ReceiptError("Open a fresh Level Watchlist to restore a different locked pick.")

    def restore(watchlist, result):
        selection = result["request"]
        watchlist.case, watchlist.result = result["case"], result
        watchlist.first, watchlist.final = selection["distance_pick"], selection["watch_pick"]

    async def reopen(watchlist, receipt_id):
        await watchlist.status()
        if not isinstance(receipt_id, str):
            raise ReceiptError("Choose a saved Level Watchlist receipt.")
        receipt = store.load(receipt_id)
        if receipt["kind"] != OPERATION or not matches(watchlist, receipt["request"]):
            raise ReceiptError("Open the original capture and flip for this receipt.")
        check_picks(watchlist, receipt["request"])
        verified = await reproduce_receipt(receipt, saved_replay=watchlist.replay)
        if verified["status"] != "verified":
            raise ReceiptError("This Level Watchlist did not reproduce exactly.")
        restore(watchlist, verified["result"])
        watchlist.receipt_id = receipt_id
        return await watchlist.status()

    async def export(request):
        slot = selected(request)
        watchlist = watchlists[slot]
        if watchlist.receipt_id is None or request.match_info["id"] != watchlist.receipt_id:
            raise ReceiptError("Save or reopen this Level Watchlist before downloading it.")
        return web.Response(body=canonical_bytes(store.load(watchlist.receipt_id)), content_type="application/json",
                            headers={"Content-Disposition": f'attachment; filename="{watchlist.replay.symbol.lower()}-level-watchlist.json"'})

    def require_pair(request):
        if len(slots) != 2 or request.query:
            raise ReceiptError("Open two saved captures to compare Watchlists.")

    def receipt_sides(receipt):
        if receipt["kind"] != comparison.OPERATION or any(w.case is None for w in watchlists.values()):
            return {}
        selection = receipt["request"]
        if same_market:
            try:
                recorded = comparison.capture_slots(selection)
            except BlindReviewError:
                return {}
            sides = {slot: recorded.get((w.replay.symbol, w.case["capture_sha256"])) for slot, w in watchlists.items()}
        else:
            sides = {slot: slot.lower() for slot in slots}
        if all(matches(watchlists[slot], selection.get(side)) for slot, side in sides.items()):
            return sides
        return {}

    async def pair_inventory():
        for item in watchlists.values():
            await item.status()
        return {"receipt_sha256": comparison_id,
                "receipts": list_receipts(receipt_sides, all(item.result is not None for item in watchlists.values()))}

    async def save_pair(name):
        nonlocal comparison_id
        if any(item.result is None for item in watchlists.values()):
            raise ReceiptError("Lock and reveal both Watches before saving the comparison.")
        name = validate_name(name)
        if comparison_id is None:
            result = comparison.assemble_result(*(watchlists[slot].result for slot in slots))
            comparison_id = store.save(assemble_receipt(name, comparison.OPERATION, result))["receipt_sha256"]
        return {"id": comparison_id}

    async def reopen_pair(receipt_id):
        nonlocal comparison_id
        if not isinstance(receipt_id, str):
            raise ReceiptError("Choose a saved Level Watchlist comparison.")
        receipt = store.load(receipt_id)
        for item in watchlists.values():
            await item.status()
        sides = receipt_sides(receipt)
        if not sides:
            raise ReceiptError("Open both original captures and flips for this comparison.")
        for slot, side in sides.items():
            check_picks(watchlists[slot], receipt["request"][side])
        if same_market:
            replays = {side: watchlists[slot].replay for slot, side in sides.items()}
            verified = await reproduce_receipt(receipt, session_replays=replays)
        else:
            verified = await reproduce_receipt(receipt, comparison_replays={s: w.replay for s, w in watchlists.items()})
        if verified["status"] != "verified":
            raise ReceiptError("This Level Watchlist comparison did not reproduce exactly.")
        for slot, side in sides.items():
            restore(watchlists[slot], verified["result"][side])
        comparison_id = receipt_id
        return {"id": comparison_id, "watchlists": {s: await w.status() for s, w in watchlists.items()}}

    def endpoint(action, field=None, *, paired=False):
        async def handle(request):
            if paired:
                require_pair(request)
                args, held, kind = [], tuple(locks.values()), comparison.OPERATION
            else:
                slot = selected(request)
                args, held, kind = [watchlists[slot]], (locks[slot],), OPERATION

            async def run():
                if field is not None:
                    body = await read_body(request)
                    if set(body) != {field}:
                        raise ReceiptError(f"Supply only {field} for this action.")
                    args.append(body[field])
                return await action(*args)

            try:
                return await run_bounded(request, run, kind=kind, locks=held)
            except BlindReviewError as exc:
                raise ReceiptError(str(exc)) from exc
        return handle

    async def export_pair(request):
        require_pair(request)
        if comparison_id is None or request.match_info["id"] != comparison_id:
            raise ReceiptError("Save or reopen this comparison before downloading it.")
        return web.Response(body=canonical_bytes(store.load(comparison_id)), content_type="application/json",
                            headers={"Content-Disposition": f'attachment; filename="{filename}"'})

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
    pair = base + "/comparison"
    app.router.add_get(pair, endpoint(pair_inventory, paired=True))
    app.router.add_post(pair + "/save", endpoint(save_pair, "name", paired=True))
    app.router.add_post(pair + "/reopen", endpoint(reopen_pair, "id", paired=True))
    app.router.add_get(pair + "/receipts/{id}/export", export_pair)
    app.on_cleanup.append(cleanup)
    return app

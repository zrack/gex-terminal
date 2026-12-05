"""Loopback workbench for independently committed, capture-bound decision briefs."""

import asyncio
from importlib.resources import files
import secrets

from aiohttp import web

from . import wind_tunnel_decision_comparison as market_comparison
from . import wind_tunnel_decision_session_comparison as session_comparison
from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_decision_brief import MARKETS, OPERATION
from .wind_tunnel_saved_investigation import investigate_saved
from .wind_tunnel_sources import saved_capture_digest
from .wind_tunnel_server import (
    MAX_JSON_BYTES, ORIGIN_KEY, TOKEN_KEY, ReceiptError, ReceiptStore, assemble_receipt,
    canonical_bytes, read_body, reproduce_receipt, run_bounded, security_boundary, validate_name,
)


def create_decision_app(workspace, *, origin, decision=None, decisions=None, token=None):
    if decision is not None:
        if decisions is not None:
            raise ReceiptError("Supply an individual decision brief or a collection of briefs.")
        decisions = {decision.replay.symbol: decision}
    decisions = dict(decisions or {})
    same_market = set(decisions) == set(session_comparison.SIDES)
    if same_market:
        slots = session_comparison.SIDES
        symbol = decisions["left"].replay.symbol
        if symbol not in MARKETS or decisions["right"].replay.symbol != symbol:
            raise ReceiptError("Choose two saved sessions for the same market.")
        for item in decisions.values():
            if item.replay.capture_sha256 is None:
                item.replay.capture_sha256 = saved_capture_digest(item.replay.path)
        if decisions["left"].replay.capture_sha256 == decisions["right"].replay.capture_sha256:
            raise ReceiptError("Choose two different saved captures.")
        labels = {"left": f"Session A · {symbol}", "right": f"Session B · {symbol}"}
        comparison = session_comparison
    else:
        if not decisions or any(slot not in MARKETS or item.replay.symbol != slot
                                for slot, item in decisions.items()):
            raise ReceiptError("Bind each decision brief to its own saved ES or NQ capture.")
        slots = [s for s in MARKETS if s in decisions]
        labels = {s: s for s in slots}
        comparison = market_comparison
    locks = {slot: asyncio.Lock() for slot in slots}
    app = web.Application(middlewares=[security_boundary], client_max_size=MAX_JSON_BYTES)
    app[ORIGIN_KEY] = origin
    app[TOKEN_KEY] = token or secrets.token_urlsafe(32)
    root = files("gex_terminal").joinpath("wind_tunnel_web")
    static = {"/": ("decision.html", "text/html"), "/static/decision.js": ("decision.js", "text/javascript"),
              "/static/contributions.js": ("contributions.js", "text/javascript"),
              "/static/contributions.css": ("contributions.css", "text/css"),
              "/static/vendor/plotly.min.js": ("vendor/plotly.min.js", "text/javascript"),
              "/static/decision.css": ("decision.css", "text/css"), "/static/app.css": ("app.css", "text/css")}
    assets = {path: (root.joinpath(name).read_bytes(), mime) for path, (name, mime) in static.items()}
    html, mime = assets["/"]
    options = "".join(f'<option value="{slot}" data-symbol="{decisions[slot].replay.symbol}">{labels[slot]}</option>'
                      for slot in slots)
    assets["/"] = (html.replace(b"{{initial_market}}", labels[slots[0]].encode())
                   .replace(b"{{market_options}}", options.encode()), mime)
    store = ReceiptStore(workspace)
    comparison_id = None

    async def asset(request):
        data, mime = assets[request.path]
        return web.Response(body=data, content_type=mime)

    def selected(request):
        if not request.query and len(slots) == 1:
            return slots[0]
        field = "session" if same_market else "symbol"
        values = request.query.getall(field, [])
        if set(request.query) != {field} or len(values) != 1 or values[0] not in decisions:
            raise ReceiptError("Select the saved capture for this decision brief.")
        return values[0]

    def matches_flip(decision, selection):
        return (decision.brief is not None and isinstance(selection, dict)
                and selection.get("capture_sha256") == decision.brief["capture_sha256"]
                and selection.get("sequence") == decision.brief["sequence"])

    def matches(decision, receipt):
        return receipt["kind"] == OPERATION and matches_flip(decision, receipt["request"])

    def inventory(matches_receipt, revealed):
        fields = ("id", "created_at", "name") if revealed else ("id", "created_at")
        return [{key: row[key] for key in fields} for row in store.list(matches=matches_receipt)]

    async def receipts(decision):
        await decision.status()
        return {"receipts": inventory(lambda r: matches(decision, r), decision.result is not None)}

    contribution_cache = {}

    async def contributions(decision):
        # Rebuild from the same capture and cutoff as the receipt, including older receipts.
        brief = (await decision.status())["brief"]
        key = (brief["symbol"], brief["capture_sha256"], brief["sequence"])
        if key not in contribution_cache:
            request = {"capture_sha256": key[1], "sequence": key[2], "remove_update": False}
            report = await investigate_saved(request, decision.replay)
            fields = ("provider", "contract_id", "strike", "option_type", "expiry", "expiry_timestamp", "delta_gex")
            contribution_cache[key] = {
                "symbol": key[0], "capture_sha256": key[1], "sequence": key[2],
                "contributions": [{field: row[field] for field in fields} for row in report["contributions"]],
                "net_gex_delta": report["net_gex_delta"],
            }
        return contribution_cache[key]

    async def submit(decision, body):
        if set(body) != {"attention", "forecast"}:
            raise ReceiptError("Supply both the attention decision and the price forecast.")
        return await decision.submit(body["attention"], body["forecast"])

    async def save(decision, body):
        if decision.result is None or set(body) != {"name"}:
            raise ReceiptError("Reveal the committed decision and enter a receipt name before saving.")
        name = validate_name(body["name"])
        if decision.receipt_id is None:
            receipt = store.save(assemble_receipt(name, OPERATION, decision.result))
            decision.receipt_id = receipt["receipt_sha256"]
        return {"id": decision.receipt_id}

    async def reopen(decision, body):
        if set(body) != {"id"} or not isinstance(body["id"], str):
            raise ReceiptError("Choose a saved decision receipt.")
        receipt = store.load(body["id"])
        await decision.status()
        if not matches(decision, receipt):
            raise ReceiptError(f"Choose a receipt for this {decision.replay.symbol} capture and flip.")
        if decision.commit and receipt["result"].get("commit") != decision.commit:
            raise ReceiptError("Open a fresh window to restore a different commitment.")
        verified = await reproduce_receipt(receipt, saved_replay=decision.replay)
        if verified["status"] != "verified":
            raise ReceiptError("The saved decision did not reproduce exactly.")
        result = verified["result"]
        decision.brief, decision.commit, decision.result = result["brief"], result["commit"], result
        decision.receipt_id = receipt["receipt_sha256"]
        return await decision.status()

    def endpoint(action, *, post=False):
        async def handle(request):
            slot = selected(request)
            decision = decisions[slot]

            async def run():
                try:
                    if post:
                        return await action(decision, await read_body(request))
                    return await action(decision)
                except BlindReviewError as exc:
                    raise ReceiptError(str(exc)) from exc
            return await run_bounded(request, run, kind=OPERATION, locks=(locks[slot],))
        return handle

    async def export(request):
        decision = decisions[selected(request)]
        if decision.receipt_id is None or request.match_info["id"] != decision.receipt_id:
            raise ReceiptError("Save or reopen this decision before exporting its receipt.")
        receipt = store.load(decision.receipt_id)
        return web.Response(body=canonical_bytes(receipt), content_type="application/json",
                            headers={"Content-Disposition": f'attachment; filename="{decision.replay.symbol.lower()}-decision-brief.json"'})

    def require_pair(request):
        if len(slots) != 2 or request.query:
            raise ReceiptError("Open two saved captures to compare their decision briefs.")

    def receipt_sides(receipt):
        """Map current panels to recorded children by capture and cutoff, in either launch order."""
        if receipt["kind"] != comparison.OPERATION or not all(item.brief for item in decisions.values()):
            return {}
        selection = receipt["request"]
        if same_market:
            try:
                recorded = session_comparison.capture_slots(selection)
            except ValueError:
                return {}
            sides = {slot: recorded.get((item.replay.symbol, item.brief["capture_sha256"]))
                     for slot, item in decisions.items()}
        else:
            sides = {slot: slot.lower() for slot in slots}
        if all(side and matches_flip(decisions[slot], selection.get(side)) for slot, side in sides.items()):
            return sides
        return {}

    async def comparison_status(request):
        require_pair(request)
        revealed = all(item.result is not None for item in decisions.values())
        rows = inventory(receipt_sides, revealed) if all(item.brief for item in decisions.values()) else []
        return web.json_response({"receipt_sha256": comparison_id, "receipts": rows})

    async def save_pair(body):
        nonlocal comparison_id
        if set(body) != {"name"} or any(item.result is None for item in decisions.values()):
            raise ReceiptError("Commit and reveal both decisions before saving the comparison.")
        name = validate_name(body["name"])
        if comparison_id is None:
            result = comparison.assemble_result(*(decisions[slot].result for slot in slots))
            receipt = store.save(assemble_receipt(name, comparison.OPERATION, result))
            comparison_id = receipt["receipt_sha256"]
        return {"id": comparison_id}

    async def reopen_pair(body):
        nonlocal comparison_id
        if set(body) != {"id"} or not isinstance(body["id"], str):
            raise ReceiptError("Choose a saved decision brief comparison.")
        receipt = store.load(body["id"])
        if receipt["kind"] != comparison.OPERATION:
            raise ReceiptError("Choose a decision brief comparison receipt.")
        for item in decisions.values():
            await item.status()
        sides = receipt_sides(receipt)
        if not sides:
            raise ReceiptError("Open both original captures and flips to restore this comparison.")
        for slot, item in decisions.items():
            selection = receipt["request"][sides[slot]]
            if item.commit and any(selection.get(k) != v for k, v in item.commit.items()):
                raise ReceiptError("Open a fresh window to restore a comparison with a different commitment.")

        if same_market:
            replays = {side: decisions[slot].replay for slot, side in sides.items()}
            verified = await reproduce_receipt(receipt, session_replays=replays)
        else:
            verified = await reproduce_receipt(receipt, comparison_replays={s: decisions[s].replay for s in slots})
        if verified["status"] != "verified":
            raise ReceiptError("The saved comparison did not reproduce exactly.")
        # Restore only after both recalculations agree. Keep any standalone receipt identity.
        for slot, item in decisions.items():
            if item.result is None:
                child = verified["result"][sides[slot]]
                item.brief, item.commit, item.result = child["brief"], child["commit"], child
        comparison_id = receipt["receipt_sha256"]
        return {"id": comparison_id, "briefs": {s: await decisions[s].status() for s in slots}}

    def pair_endpoint(action):
        async def handle(request):
            require_pair(request)

            async def run():
                try:
                    return await action(await read_body(request))
                except BlindReviewError as exc:
                    raise ReceiptError(str(exc)) from exc
            return await run_bounded(request, run, kind=comparison.OPERATION, locks=tuple(locks.values()))
        return handle

    async def export_pair(request):
        require_pair(request)
        if comparison_id is None or request.match_info["id"] != comparison_id:
            raise ReceiptError("Save or reopen this comparison before downloading its receipt.")
        markets = "-".join(decisions[slot].replay.symbol.lower() for slot in slots)
        return web.Response(body=canonical_bytes(store.load(comparison_id)), content_type="application/json",
                            headers={"Content-Disposition": f'attachment; filename="{markets}-decision-comparison.json"'})

    async def cleanup(_):
        store.close()
        for item in decisions.values():
            item.replay.close()

    for path in assets:
        app.router.add_get(path, asset)
    base = "/api/decision-brief"
    app.router.add_get(base, endpoint(lambda item: item.status()))
    app.router.add_get(base + "/contributions", endpoint(contributions))
    app.router.add_get(base + "/receipts", endpoint(receipts))
    for path, action in (("/commit", submit), ("/save", save), ("/reopen", reopen)):
        app.router.add_post(base + path, endpoint(action, post=True))
    app.router.add_get(base + "/receipts/{id}/export", export)
    pair_base = base + "/comparison"
    app.router.add_get(pair_base, comparison_status)
    app.router.add_post(pair_base + "/save", pair_endpoint(save_pair))
    app.router.add_post(pair_base + "/reopen", pair_endpoint(reopen_pair))
    app.router.add_get(pair_base + "/receipts/{id}/export", export_pair)
    app.on_cleanup.append(cleanup)
    return app

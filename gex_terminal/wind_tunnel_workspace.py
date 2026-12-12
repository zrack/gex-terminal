"""Local entry point for Wind Tunnel. Each research session owns an isolated origin."""

import asyncio
from importlib.resources import files
from pathlib import Path
import re
import secrets
import socket

from aiohttp import web

from . import wind_tunnel_cli as cli
from .session_capture import verify_captured_session_file
from .wind_tunnel_server import (
    LOCK_KEY, ORIGIN_KEY, TOKEN_KEY, ReceiptError, read_body, run_bounded, security_boundary,
)
from .wind_tunnel_sources import saved_capture_digest
from .workspace_history import History


LIMITS = {
    "explore": (0, 2), "blind-study": (0, 8), "blind-review": (1, 2),
    "decision-brief": (1, 2), "level-watchlist": (1, 2),
    "watch-scorecard": (2, 12), "two-pass-scorecard": (2, 12),
}
MAX_WINDOWS = 8
MAX_FILES = 24


def register_captures(captures):
    """Register only operator-supplied, normalized local captures under content IDs."""
    if len(captures) > MAX_FILES:
        raise ReceiptError(f"Register up to {MAX_FILES} saved sessions at a time.")
    catalog = {}
    streams = set()
    for symbol, path in captures:
        path = Path(path).expanduser().absolute()
        try:
            header, footer, stats = verify_captured_session_file(path)
        except (OSError, ValueError) as exc:
            raise ReceiptError("Select completed, readable ES or NQ captures.") from exc
        source = header.get("source")
        if (symbol not in ("ES", "NQ") or not isinstance(source, dict) or source.get("symbol") != symbol
                or header.get("normalized_contract") != "gex-terminal.normalized-message"):
            raise ReceiptError("Each registered file must match the specified ES or NQ market.")
        identity = (symbol, footer["message_sha256"])
        if identity in streams:
            raise ReceiptError("Register each saved session only once.")
        streams.add(identity)
        catalog[stats["sha256"]] = (symbol, path)
    return catalog


def selection(body, catalog, *, launching):
    if set(body) != {"mode", "captures"}:
        raise ReceiptError("Choose a workspace mode and registered sessions.")
    mode, ids = body["mode"], body["captures"]
    if not isinstance(mode, str) or mode not in LIMITS:
        raise ReceiptError("Unknown workspace mode.")
    if (not isinstance(ids, list) or len(ids) > MAX_FILES
            or any(not isinstance(key, str) or key not in catalog for key in ids)
            or len(set(ids)) != len(ids)):
        raise ReceiptError("Choose distinct sessions from the registered list.")
    if launching:
        minimum, maximum = LIMITS[mode]
        if not minimum <= len(ids) <= maximum:
            raise ReceiptError(f"This mode accepts {minimum} to {maximum} saved sessions.")
        if mode in ("blind-study", "watch-scorecard", "two-pass-scorecard"):
            if len({catalog[key][0] for key in ids}) > 1:
                raise ReceiptError("Choose sessions from one market for this study.")
    return mode, ids


class Windows:
    """Retain the CLI's ExitStack, replay objects, and reveal locks until stopped."""

    def __init__(self, history, catalog):
        self.history = history
        self.catalog = catalog
        self.active = {}

    async def close(self):
        tasks = [task for task, _ in self.active.values()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self.active.clear()

    async def launch(self, mode, ids):
        key = (mode, tuple(ids))
        if key in self.active:
            task, url = self.active[key]
            if not task.done():
                return url
            del self.active[key]
        if len(self.active) >= MAX_WINDOWS:
            raise ReceiptError("Save your work and close active sessions before starting more.")
        flags = [] if mode == "explore" else ["--" + mode]
        options = cli.parser().parse_args(["serve", "--no-browser", "--port", "0", *flags])
        options.workspace = self.history.store(mode)
        selected = {"ES": [], "NQ": []}
        for capture_id in ids:
            market, path = self.catalog[capture_id]
            if await asyncio.to_thread(saved_capture_digest, path) != capture_id:
                raise ReceiptError("The selected session changed. Register the original capture again.")
            selected[market].append(path)
        options.saved_es_capture, options.saved_nq_capture = selected["ES"], selected["NQ"]

        ready = asyncio.get_running_loop().create_future()
        pinned = {self.catalog[item][1]: item for item in ids}
        binding = cli.child_ready.set((ready, pinned))
        try:
            task = asyncio.create_task(cli.run(options))
        finally:
            cli.child_ready.reset(binding)
        try:
            await asyncio.wait((task, ready), return_when=asyncio.FIRST_COMPLETED)
            if task.done():
                task.result()
                raise ReceiptError("The requested session ended during startup.")
            url = ready.result()
            self.active[key] = task, url
            return url
        except BaseException:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            raise


def create_workspace_app(workspace, catalog, *, origin):
    if not re.fullmatch(r"http://127\.0\.0\.1:[0-9]{1,5}", origin):
        raise ValueError("Wind Tunnel only serves a loopback origin.")
    app = web.Application(middlewares=[security_boundary], client_max_size=32 * 1024)
    app[ORIGIN_KEY], app[TOKEN_KEY] = origin, secrets.token_urlsafe(32)
    app[LOCK_KEY] = asyncio.Lock()
    root = files("gex_terminal").joinpath("wind_tunnel_web")
    assets = {
        "/": (root.joinpath("workspace.html").read_bytes(), "text/html"),
        "/static/workspace.css": (root.joinpath("workspace.css").read_bytes(), "text/css"),
        "/static/workspace.js": (root.joinpath("workspace.js").read_bytes(), "text/javascript"),
    }
    captures = [{"id": key, "symbol": sym, "name": path.name} for key, (sym, path) in catalog.items()]
    history = History(workspace)
    windows = Windows(history, catalog)

    async def asset(request):
        data, mime = assets[request.path]
        return web.Response(body=data, content_type=mime)

    async def summary(request):
        async def inventory():
            return {"captures": captures, **await asyncio.to_thread(history.summary)}

        return await run_bounded(request, inventory)

    async def update(request):
        body = await read_body(request)

        async def apply():
            if request.path == "/api/close":
                if body:
                    raise ReceiptError("Close sessions accepts an empty object.")
                await windows.close()
                return {"ok": True}
            launch = request.path == "/api/launch"
            mode, ids = selection(body, catalog, launching=launch)
            if launch:
                return {"url": await windows.launch(mode, ids)}
            history.save(mode, ids)
            return {"ok": True}

        return await run_bounded(request, apply, kind="investigation-timeline")

    async def cleanup(_):
        await windows.close()
        history.close()

    try:
        for path in assets:
            app.router.add_get(path, asset)
        app.router.add_get("/api/workspace", summary)
        for route in ("launch", "preferences", "close"):
            app.router.add_post("/api/" + route, update)
        from .personal_baseline import add_routes
        from .ledger_io import add_routes as add_ledger_routes
        add_routes(app, history, catalog)
        add_ledger_routes(app, history)
        app.on_cleanup.append(cleanup)
    except BaseException:
        history.close()
        raise
    return app


async def start_workspace(workspace, captures=(), *, port=8765):
    if type(port) is not int or not 0 <= port <= 65535:
        raise ReceiptError("Port must be between 0 and 65535.")
    catalog = await asyncio.to_thread(register_captures, captures)
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    runner = None
    try:
        listener.bind(("127.0.0.1", port))
        listener.setblocking(False)
        origin = f"http://127.0.0.1:{listener.getsockname()[1]}"
        app = create_workspace_app(workspace, catalog, origin=origin)
        runner = web.AppRunner(app, access_log=None, shutdown_timeout=5, handler_cancellation=True)
        await runner.setup()
        await web.SockSite(runner, listener).start()
        return runner, origin + "/#cap=" + app[TOKEN_KEY]
    except BaseException:
        if runner:
            await runner.cleanup()
        listener.close()
        raise

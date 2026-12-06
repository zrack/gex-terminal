"""Reproduce two Level Watchlists from distinct saved sessions of one market."""

import hashlib
from importlib.resources import files

from . import wind_tunnel as wind
from . import wind_tunnel_level_watchlist as levels
from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_decision_brief import MARKETS
from .wind_tunnel_saved_receipt_compat import matches_es_only_build, with_recorded_identity


OPERATION = "level-watchlist-session-comparison"
SIDES = ("left", "right")


def calculation_identity():
    identity = levels.calculation_identity()
    module = files("gex_terminal").joinpath("wind_tunnel_level_session_comparison.py")
    identity["implementation"][module.name] = hashlib.sha256(module.read_bytes()).hexdigest()
    return identity


def capture_slots(request):
    if (not isinstance(request, dict) or set(request) != {"schema", "operation", "symbol", *SIDES}
            or request["schema"] != wind.REQUEST_SCHEMA or request["operation"] != OPERATION
            or request["symbol"] not in MARKETS):
        raise BlindReviewError("Choose two saved Level Watchlists for the same market.")
    slots = {}
    for side in SIDES:
        child = request[side]
        if (not isinstance(child, dict)
                or set(child) != {"schema", "operation", "sequence", "capture_sha256", "distance_pick", "watch_pick"}
                or child["schema"] != wind.REQUEST_SCHEMA or child["operation"] != levels.OPERATION):
            raise BlindReviewError("Both sessions require their original locked Watches.")
        try:
            levels.flip_request({k: child[k] for k in ("capture_sha256", "sequence")}, request["symbol"])
        except ValueError as exc:
            raise BlindReviewError("Each Watch requires a valid capture checksum and flip sequence.") from exc
        slots[request["symbol"], child["capture_sha256"]] = side
    if len(slots) != 2:
        raise BlindReviewError("Choose two different saved captures.")
    return slots


def assemble_result(left, right):
    symbol = left["case"]["symbol"]
    if right["case"]["symbol"] != symbol:
        raise BlindReviewError("Choose two saved sessions for the same market.")
    children = {"left": left, "right": right}
    request = {"schema": wind.REQUEST_SCHEMA, "operation": OPERATION, "symbol": symbol,
               **{side: child["request"] for side, child in children.items()}}
    capture_slots(request)
    current = levels.calculation_identity()
    for side, child in children.items():
        if child["calculation"] != current:
            if symbol != "ES" or not matches_es_only_build(levels.OPERATION, child["calculation"], current):
                raise BlindReviewError("The comparison requires compatible Level Watchlist calculations.")
            children[side] = with_recorded_identity(child, current)
    identity = calculation_identity()
    result = {"schema": f"gex-terminal.wind-tunnel.{OPERATION}.v1", "version": wind.VERSION,
              "request": request, "request_sha256": wind._sha(request), "calculation": identity,
              "calculation_fingerprint": wind._sha(identity), **children}
    result["result_sha256"] = wind._sha(result)
    return result


async def reproduce(request, replays):
    results = {}
    for (symbol, _), side in capture_slots(request).items():
        replay = (replays or {}).get(side)
        if replay is None or replay.symbol != symbol:
            raise BlindReviewError(f"Open both original saved {symbol} sessions to verify this comparison.")
        results[side] = await levels.reproduce(request[side], replay)
    return assemble_result(**results)

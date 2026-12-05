"""Compare two independently committed decision briefs for one futures market."""

from collections.abc import Mapping
import hashlib
from importlib.resources import files

from . import wind_tunnel as wind
from . import wind_tunnel_decision_brief as brief
from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_saved_receipt_compat import matches_es_only_build, with_recorded_identity


OPERATION = "decision-session-comparison"
SIDES = ("left", "right")


def calculation_identity():
    identity = brief.calculation_identity()
    module = files("gex_terminal").joinpath("wind_tunnel_decision_session_comparison.py")
    identity["implementation"][module.name] = hashlib.sha256(module.read_bytes()).hexdigest()
    return identity


def capture_slots(request):
    if (not isinstance(request, Mapping) or set(request) != {"schema", "operation", "symbol", *SIDES}
            or request["schema"] != wind.REQUEST_SCHEMA or request["operation"] != OPERATION
            or request["symbol"] not in brief.MARKETS):
        raise BlindReviewError("Choose two decision briefs from the same ES or NQ market.")
    slots = {}
    for side in SIDES:
        child = request[side]
        if (not isinstance(child, Mapping)
                or set(child) != {"schema", "operation", "capture_sha256", "sequence", "attention", "forecast", "committed_at"}
                or child["schema"] != wind.REQUEST_SCHEMA or child["operation"] != brief.OPERATION):
            raise BlindReviewError("Each session requires its original committed decision.")
        brief.choices(child["attention"], child["forecast"])
        try:
            brief.flip_request({key: child[key] for key in ("capture_sha256", "sequence")}, request["symbol"])
        except ValueError as exc:
            raise BlindReviewError("Each session requires a valid capture checksum and flip sequence.") from exc
        slots[request["symbol"], child["capture_sha256"]] = side
    if len(slots) != 2:
        raise BlindReviewError("Choose two distinct saved captures for this comparison.")
    return slots


def assemble_result(left, right):
    symbol = left["brief"]["symbol"]
    if right["brief"]["symbol"] != symbol:
        raise BlindReviewError("Choose two saved sessions for the same market.")
    children = {"left": left, "right": right}
    request = {"schema": wind.REQUEST_SCHEMA, "operation": OPERATION, "symbol": symbol,
               **{side: child["request"] for side, child in children.items()}}
    capture_slots(request)
    child_identity = brief.calculation_identity()
    for side, child in children.items():
        if child["calculation"] != child_identity:
            if symbol != "ES" or not matches_es_only_build(brief.OPERATION, child["calculation"], child_identity):
                raise BlindReviewError("The decision briefs require a compatible calculation build.")
            children[side] = with_recorded_identity(child, child_identity)
    identity = calculation_identity()
    result = {"schema": f"gex-terminal.wind-tunnel.{OPERATION}.v1", "version": wind.VERSION,
              "request": request, "request_sha256": wind._sha(request),
              "calculation": identity, "calculation_fingerprint": wind._sha(identity), **children}
    result["result_sha256"] = wind._sha(result)
    return result


async def decision_session_comparison(request, replays):
    slots = capture_slots(request)
    results = {}
    for (symbol, _), side in slots.items():
        replay = (replays or {}).get(side)
        if replay is None or replay.symbol != symbol:
            raise BlindReviewError(f"Open both original saved {symbol} captures to verify this comparison.")
        results[side] = await brief.decision_brief(request[side], replay)
    return assemble_result(**results)

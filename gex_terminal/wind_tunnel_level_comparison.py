"""Reproduce both market-specific Level Watch decisions from their original captures."""

import hashlib
from importlib.resources import files

from . import wind_tunnel as wind
from . import wind_tunnel_level_watchlist as levels
from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_decision_brief import MARKETS
from .wind_tunnel_saved_receipt_compat import matches_es_only_build, with_recorded_identity


OPERATION = "level-watchlist-comparison"


def calculation_identity():
    identity = levels.calculation_identity()
    module = files("gex_terminal").joinpath("wind_tunnel_level_comparison.py")
    identity["implementation"][module.name] = hashlib.sha256(module.read_bytes()).hexdigest()
    return identity


def normalize_request(request):
    if (not isinstance(request, dict) or set(request) != {"schema", "operation", "es", "nq"}
            or request["schema"] != wind.REQUEST_SCHEMA or request["operation"] != OPERATION):
        raise BlindReviewError("Choose an ES and NQ Level Watchlist comparison.")
    for symbol in MARKETS:
        child = request[symbol.lower()]
        if not isinstance(child, dict) or child.get("operation") != levels.OPERATION:
            raise BlindReviewError(f"The comparison requires a locked {symbol} Watch.")
        try:
            levels.flip_request({k: child.get(k) for k in ("capture_sha256", "sequence")}, symbol)
        except ValueError as exc:
            raise BlindReviewError(f"The comparison requires a valid {symbol} capture and flip.") from exc
    if request["es"]["capture_sha256"] == request["nq"]["capture_sha256"]:
        raise BlindReviewError("Choose distinct saved ES and NQ captures.")
    return request


def assemble_result(es, nq):
    if es["case"]["symbol"] != "ES" or nq["case"]["symbol"] != "NQ":
        raise BlindReviewError("Bind each Watch to its own saved market.")
    request = normalize_request({"schema": wind.REQUEST_SCHEMA, "operation": OPERATION,
                                 "es": es["request"], "nq": nq["request"]})
    current = levels.calculation_identity()
    if es["calculation"] != current and matches_es_only_build(levels.OPERATION, es["calculation"], current):
        es = with_recorded_identity(es, current)
    if es["calculation"] != current or nq["calculation"] != current:
        raise BlindReviewError("The comparison requires compatible Level Watchlist calculations.")
    identity = calculation_identity()
    result = {"schema": f"gex-terminal.wind-tunnel.{OPERATION}.v1", "version": wind.VERSION,
              "request": request, "request_sha256": wind._sha(request), "calculation": identity,
              "calculation_fingerprint": wind._sha(identity), "es": es, "nq": nq}
    result["result_sha256"] = wind._sha(result)
    return result


async def reproduce(request, replays):
    request = normalize_request(request)
    results = {}
    for symbol in MARKETS:
        replay = (replays or {}).get(symbol)
        if replay is None or replay.symbol != symbol:
            raise BlindReviewError(f"Open the original saved {symbol} capture to reproduce this comparison.")
        results[symbol] = await levels.reproduce(request[symbol.lower()], replay)
    return assemble_result(results["ES"], results["NQ"])

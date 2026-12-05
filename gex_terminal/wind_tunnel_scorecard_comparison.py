"""Reproduce one pair of independently committed ES and NQ scorecards."""

import hashlib
from importlib.resources import files

from . import wind_tunnel as wind
from . import wind_tunnel_two_pass as two_pass
from . import wind_tunnel_watch_scorecard as watch
from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_decision_brief import MARKETS
from .wind_tunnel_saved_receipt_compat import matches_es_only_build, with_recorded_identity

OPERATION = "scorecard-comparison"
PRODUCERS = {watch.OPERATION: watch, two_pass.OPERATION: two_pass}


def calculation_identity():
    # Each embedded result also binds the scoring implementation for its mode.
    identity = watch.calculation_identity()
    module = files("gex_terminal").joinpath("wind_tunnel_scorecard_comparison.py")
    identity["implementation"][module.name] = hashlib.sha256(module.read_bytes()).hexdigest()
    return identity


def selections(request):
    if (not isinstance(request, dict) or set(request) != {"schema", "operation", "mode", "es", "nq"}
            or request["schema"] != wind.REQUEST_SCHEMA or request["operation"] != OPERATION
            or request["mode"] not in (watch.OPERATION, two_pass.OPERATION)):
        raise BlindReviewError("Choose a comparison from one scorecard mode.")
    children = {}
    for symbol in MARKETS:
        child = request[symbol.lower()]
        if (not isinstance(child, dict) or child.get("symbol") != symbol or child.get("operation") != request["mode"]
                or not isinstance(child.get("sequences"), dict)):
            raise BlindReviewError(f"The comparison needs its original {symbol} scorecard.")
        children[symbol] = child
    if children["ES"]["sequences"].keys() & children["NQ"]["sequences"].keys():
        raise BlindReviewError("Use distinct captures for the two markets.")
    return children


def assemble_result(mode, es, nq):
    sides = {"es": es, "nq": nq}
    request = {"schema": wind.REQUEST_SCHEMA, "operation": OPERATION, "mode": mode,
               "es": es["request"], "nq": nq["request"]}
    selections(request)
    identity = PRODUCERS[mode].calculation_identity()
    for side, result in sides.items():
        recorded = result["calculation"]
        if recorded != identity:
            if side != "es" or not matches_es_only_build(mode, recorded, identity):
                raise BlindReviewError("The scorecards need a compatible calculation build.")
            sides[side] = with_recorded_identity(result, identity)
    identity = calculation_identity()
    result = {"schema": "gex-terminal.wind-tunnel.scorecard-comparison.v1", "version": wind.VERSION,
              "request": request, "request_sha256": wind._sha(request), "calculation": identity,
              "calculation_fingerprint": wind._sha(identity), **sides}
    result["result_sha256"] = wind._sha(result)
    return result


async def reproduce(request, captures):
    children = selections(request)
    if not isinstance(captures, dict) or set(captures) != set(MARKETS):
        raise BlindReviewError("Supply the original ES and NQ captures for this comparison.")
    for symbol, child in children.items():
        if not isinstance(captures[symbol], dict) or captures[symbol].keys() != child["sequences"].keys():
            raise BlindReviewError(f"Supply exactly the selected {symbol} captures.")
    producer = PRODUCERS[request["mode"]]
    es = await producer.reproduce(children["ES"], captures["ES"])
    nq = await producer.reproduce(children["NQ"], captures["NQ"])
    return assemble_result(request["mode"], es, nq)

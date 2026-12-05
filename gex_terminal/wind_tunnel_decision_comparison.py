"""One reproducible comparison of two independently committed price-test decisions."""

import hashlib
from importlib.resources import files
from collections.abc import Mapping

from . import wind_tunnel as wind
from . import wind_tunnel_decision_brief as brief
from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_saved_receipt_compat import matches_es_only_build, with_recorded_identity


OPERATION = "decision-brief-comparison"


def calculation_identity():
    identity = brief.calculation_identity()
    module = files("gex_terminal").joinpath("wind_tunnel_decision_comparison.py")
    identity["implementation"][module.name] = hashlib.sha256(module.read_bytes()).hexdigest()
    return identity


def normalize_request(request):
    if (not isinstance(request, Mapping) or set(request) != {"schema", "operation", "es", "nq"}
            or request["schema"] != wind.REQUEST_SCHEMA or request["operation"] != OPERATION):
        raise BlindReviewError("Choose an ES and NQ decision brief comparison.")
    for market in brief.MARKETS:
        child = request[market.lower()]
        if not isinstance(child, dict) or child.get("operation") != brief.OPERATION:
            raise BlindReviewError(f"The comparison requires a committed {market} decision brief.")
        try:
            brief.flip_request({key: child.get(key) for key in ("capture_sha256", "sequence")}, market)
        except ValueError as exc:
            raise BlindReviewError(f"The comparison requires a valid {market} capture and flip.") from exc
    if request["es"]["capture_sha256"] == request["nq"]["capture_sha256"]:
        raise BlindReviewError("Choose distinct ES and NQ captures.")
    return dict(request)


def assemble_result(es, nq):
    """Use the same capture-bound decisions for saving and offline reproduction."""
    if es["brief"]["symbol"] != "ES" or nq["brief"]["symbol"] != "NQ":
        raise BlindReviewError("The comparison requires an ES brief and an NQ brief.")
    request = normalize_request({"schema": wind.REQUEST_SCHEMA, "operation": OPERATION,
                                 "es": es["request"], "nq": nq["request"]})
    child_identity = brief.calculation_identity()
    if es["calculation"] != child_identity and matches_es_only_build(brief.OPERATION, es["calculation"], child_identity):
        es = with_recorded_identity(es, child_identity)
    if any(child["calculation"] != child_identity for child in (es, nq)):
        raise BlindReviewError("The comparison needs decision briefs from a compatible calculation build.")
    identity = calculation_identity()
    result = {"schema": f"gex-terminal.wind-tunnel.{OPERATION}.v1", "version": wind.VERSION,
              "request": request, "request_sha256": wind._sha(request),
              "calculation": identity, "calculation_fingerprint": wind._sha(identity), "es": es, "nq": nq}
    result["result_sha256"] = wind._sha(result)
    return result


async def decision_comparison(request, replays):
    request = normalize_request(request)
    results = {}
    for symbol in brief.MARKETS:
        replay = (replays or {}).get(symbol)
        if replay is None or replay.symbol != symbol:
            raise BlindReviewError(f"Open the original saved {symbol} capture to reproduce this comparison.")
        results[symbol] = await brief.decision_brief(request[symbol.lower()], replay)
    return assemble_result(results["ES"], results["NQ"])

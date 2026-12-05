"""Pair two capture-bound scorecards by set, including two from the same market."""

import hashlib
from importlib.resources import files

from . import wind_tunnel as wind
from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_decision_brief import MARKETS
from .wind_tunnel_saved_receipt_compat import matches_es_only_build, with_recorded_identity
from .wind_tunnel_scorecard_comparison import PRODUCERS
from . import wind_tunnel_watch_scorecard as watch

OPERATION = "scorecard-set-comparison"
SIDES = ("a", "b")


def calculation_identity():
    identity = watch.calculation_identity()
    source = files("gex_terminal").joinpath("wind_tunnel_scorecard_sets.py")
    identity["implementation"][source.name] = hashlib.sha256(source.read_bytes()).hexdigest()
    return identity


def selections(request):
    if (not isinstance(request, dict) or set(request) != {"schema", "operation", "mode", *SIDES}
            or request["schema"] != wind.REQUEST_SCHEMA or request["operation"] != OPERATION
            or not isinstance(request["mode"], str) or request["mode"] not in PRODUCERS):
        raise BlindReviewError("Choose a saved Set A/B comparison from one scorecard mode.")
    children = {side: request[side] for side in SIDES}
    for side, child in children.items():
        if (not isinstance(child, dict) or child.get("symbol") not in MARKETS
                or child.get("operation") != request["mode"] or not isinstance(child.get("sequences"), dict)):
            raise BlindReviewError(f"Set {side.upper()} needs its original ES or NQ scorecard.")
    if children["a"]["sequences"].keys() & children["b"]["sequences"].keys():
        raise BlindReviewError("Choose distinct captures for Set A and Set B.")
    return children


def assemble_result(mode, a, b):
    results = {"a": a, "b": b}
    request = {"schema": wind.REQUEST_SCHEMA, "operation": OPERATION, "mode": mode,
               "a": a["request"], "b": b["request"]}
    selections(request)
    current = PRODUCERS[mode].calculation_identity()
    for side, child in results.items():
        if child["calculation"] != current:
            if child["request"]["symbol"] != "ES" or not matches_es_only_build(mode, child["calculation"], current):
                raise BlindReviewError(f"Set {side.upper()} requires a compatible calculation build.")
            results[side] = with_recorded_identity(child, current)
    identity = calculation_identity()
    result = {"schema": "gex-terminal.wind-tunnel.scorecard-set-comparison.v1", "version": wind.VERSION,
              "request": request, "request_sha256": wind._sha(request), "calculation": identity,
              "calculation_fingerprint": wind._sha(identity), **results}
    result["result_sha256"] = wind._sha(result)
    return result


async def reproduce(request, captures):
    children = selections(request)
    if not isinstance(captures, dict) or set(captures) != set(SIDES):
        raise BlindReviewError("Supply the original Set A and Set B captures.")
    for side, child in children.items():
        if not isinstance(captures[side], dict) or captures[side].keys() != child["sequences"].keys():
            raise BlindReviewError(f"Supply exactly the captures selected for Set {side.upper()}.")
    producer = PRODUCERS[request["mode"]]
    a = await producer.reproduce(children["a"], captures["a"])
    b = await producer.reproduce(children["b"], captures["b"])
    return assemble_result(request["mode"], a, b)

"""Commit a distance-only ES or NQ read, then a GEX-informed read at the same cutoffs."""

from datetime import datetime, timedelta, timezone
import hashlib
from importlib.resources import files

from . import wind_tunnel as wind
from . import wind_tunnel_decision_brief as decision
from . import wind_tunnel_watch_scorecard as watch
from .wind_tunnel_blind_review import BlindReviewError


OPERATION = "two-pass-scorecard"
MAX_CAPTURES = watch.MAX_CAPTURES
DISTANCE_FIELDS = ("sequence", "cutoff", "spot", "level", "distance_ticks")


def calculation_identity():
    identity = watch.calculation_identity()
    module = files("gex_terminal").joinpath("wind_tunnel_two_pass.py")
    identity["implementation"][module.name] = hashlib.sha256(module.read_bytes()).hexdigest()
    return identity


def _utc(stamp):
    try:
        moment = datetime.fromisoformat(stamp)
        if moment.utcoffset() == timedelta(0):
            return moment
    except (ValueError, TypeError):
        pass
    raise BlindReviewError("Each read needs a UTC commitment timestamp.")


def _watched(calls):
    return {key for key, call in calls.items() if call["attention"] == "watch"}


def _validate_swaps(first, final, pairs):
    added, dropped = final - first, first - final
    if (not isinstance(pairs, dict) or pairs.keys() != added
            or any(not isinstance(k, str) for k in pairs.values()) or set(pairs.values()) != dropped):
        raise BlindReviewError("Match every added Watch to a different dropped Watch.")
    return dict(pairs)


def _swap_results(pairs, rows):
    changes = []
    for added, dropped in sorted(pairs.items()):
        add_test = rows[added]["outcome"]["actual"]
        drop_test = rows[dropped]["outcome"]["actual"]
        delta = None if None in (add_test, drop_test) else int(add_test == "tests") - int(drop_test == "tests")
        changes.append({"added": added, "dropped": dropped, "delta": delta})
    return changes


class TwoPassScorecard(watch.WatchScorecard):
    def __init__(self, paths, *, symbol="ES"):
        super().__init__(paths, symbol=symbol)
        self.first_read = None

    def status(self):
        state = super().status()
        state.update(mode=OPERATION, first_read=self.first_read,
                     first_sha256=wind._sha(self.first_read) if self.first_read else None,
                     final_pairs=self.request["pairs"] if self.request else None)
        if state["stage"] == "blind":
            if self.first_read is None:
                state["stage"] = "distance"
                # Construct the public payload from an allowlist. No driver, removal or sign data crosses the API.
                state["cases"] = {key: {"brief": {f: item["brief"][f] for f in DISTANCE_FIELDS}}
                                  for key, item in self.cases.items()}
            else:
                state["stage"] = "evidence"
        return state

    def lock_first(self, study_id, calls, *, stamp=None):
        if not self.cases or self.study_id != study_id:
            raise BlindReviewError("Open the matching study before committing the first read.")
        calls = watch.validate_calls(calls, self.cases, self.budget)
        if self.first_read is None:
            stamp = datetime.now(timezone.utc).isoformat() if stamp is None else stamp
            _utc(stamp)
            self.first_read = {"study_id": study_id, "calls": calls, "committed_at": stamp}
        elif self.first_read["calls"] != calls:
            raise BlindReviewError("The distance-only read has already been committed.")
        return self.first_read

    async def submit(self, study_id, calls, *, first_sha256, pairs, stamp=None):
        if (not self.first_read or self.study_id != study_id
                or wind._sha(self.first_read) != first_sha256):
            raise BlindReviewError("Lock the matching distance-only read before committing the evidence read.")
        calls = watch.validate_calls(calls, self.cases, self.budget)
        first_calls = self.first_read["calls"]
        first, final = _watched(first_calls), _watched(calls)
        pairs = _validate_swaps(first, final, pairs)
        if self.request is None:
            first_time = _utc(self.first_read["committed_at"])
            if stamp is None:
                stamp = max(datetime.now(timezone.utc), first_time).isoformat()
            if _utc(stamp) < first_time:
                raise BlindReviewError("The evidence commitment must follow the distance-only read.")
            self.request = {"schema": wind.REQUEST_SCHEMA, "operation": OPERATION, "symbol": self.symbol, "budget": self.budget,
                            "sequences": {k: c["brief"]["sequence"] for k, c in self.cases.items()},
                            "first_read": self.first_read, "first_sha256": first_sha256,
                            "calls": calls, "pairs": pairs, "committed_at": stamp}
        elif calls != self.request["calls"] or pairs != self.request["pairs"]:
            raise BlindReviewError("The evidence read and its swaps have already been committed.")
        if self.result:
            return self.result

        closest = set(sorted(self.cases, key=lambda k: (abs(self.cases[k]["brief"]["distance_ticks"]), k))[:self.budget])
        rows = {}
        for key, case in self.cases.items():
            outcome = await decision.observe_prices(self.replays[key], case["brief"])
            rows[key] = {"closest_wall": key in closest, "first_call": first_calls[key], "call": calls[key],
                         "cutoff": case, "outcome": outcome}
        scored = [row for row in rows.values() if row["outcome"]["actual"] is not None]
        changes = _swap_results(pairs, rows)
        deltas = [change["delta"] for change in changes]
        net_tests_gained = None if None in deltas else sum(deltas)
        identity = calculation_identity()
        result = {"schema": "gex-terminal.wind-tunnel.two-pass-scorecard.v1", "version": wind.VERSION,
                  "request": self.request, "request_sha256": wind._sha(self.request),
                  "calculation": identity, "calculation_fingerprint": wind._sha(identity),
                  "cases": rows, "swaps": changes, "net_tests_gained": net_tests_gained,
                  "distance_read": watch.score(rows, first),
                  "operator": watch.score(rows, final), "closest": watch.score(rows, closest),
                  "baseline": "smallest_absolute_distance_ticks_then_capture_sha256",
                  "first_forecast_correct": sum(r["first_call"]["forecast"] == r["outcome"]["actual"] for r in scored),
                  "forecast_correct": sum(r["call"]["forecast"] == r["outcome"]["actual"] for r in scored),
                  "forecast_scored": len(scored), "unscored": len(rows) - len(scored)}
        result["result_sha256"] = wind._sha(result)
        self.result = result
        return result

    def restore(self, result, receipt_id):
        super().restore(result, receipt_id)
        self.first_read = self.request["first_read"]


async def reproduce(request, paths):
    fields = {"schema", "operation", "symbol", "budget", "sequences", "first_read", "first_sha256",
              "calls", "pairs", "committed_at"}
    if (not isinstance(request, dict) or set(request) != fields or request["schema"] != wind.REQUEST_SCHEMA
            or request["operation"] != OPERATION or request["symbol"] not in decision.MARKETS or not isinstance(paths, dict)
            or not isinstance(request["sequences"], dict) or set(request["sequences"]) != set(paths)
            or any(type(seq) is not int or seq < 1 for seq in request["sequences"].values())):
        raise BlindReviewError("Choose the original saved captures and flips for this two-pass review.")
    first = request["first_read"]
    if not isinstance(first, dict) or set(first) != {"study_id", "calls", "committed_at"}:
        raise BlindReviewError("The receipt requires its locked distance-only read.")
    _utc(first["committed_at"])
    _utc(request["committed_at"])
    study = TwoPassScorecard(paths, symbol=request["symbol"])
    try:
        await study.start(list(paths), request["budget"])
        if any(case["brief"]["sequence"] != request["sequences"][k] for k, case in study.cases.items()):
            raise BlindReviewError("The original scorecard flips could not be reproduced.")
        study.lock_first(first["study_id"], first["calls"], stamp=first["committed_at"])
        return await study.submit(study.study_id, request["calls"], first_sha256=request["first_sha256"],
                                  pairs=request["pairs"], stamp=request["committed_at"])
    finally:
        study.close()

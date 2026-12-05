"""Blind allocation of a fixed watch budget across saved ES or NQ decision briefs."""

from datetime import datetime, timedelta, timezone
import hashlib
from importlib.resources import files

from . import wind_tunnel as wind
from . import wind_tunnel_decision_brief as decision
from .wind_tunnel_blind_review import BlindReviewError
from .wind_tunnel_saved_investigation import investigate_saved
from .wind_tunnel_saved_replay import SavedReplay


OPERATION = "watch-scorecard"
MAX_CAPTURES = 12


def calculation_identity():
    identity = decision.calculation_identity()
    source = files("gex_terminal").joinpath("wind_tunnel_watch_scorecard.py")
    identity["implementation"][source.name] = hashlib.sha256(source.read_bytes()).hexdigest()
    return identity


def selection(ids, budget, available):
    if (not isinstance(ids, list) or not 2 <= len(ids) <= MAX_CAPTURES
            or any(not isinstance(key, str) or key not in available for key in ids)
            or len(set(ids)) != len(ids)):
        raise BlindReviewError(f"Choose 2 to {MAX_CAPTURES} distinct registered captures from one market.")
    if type(budget) is not int or not 1 <= budget < len(ids):
        raise BlindReviewError("Choose at least one Watch and leave at least one Pass.")
    return sorted(ids)


def validate_calls(calls, cases, budget):
    if not isinstance(calls, dict) or set(calls) != set(cases):
        raise BlindReviewError("Make both calls for every selected capture.")
    normalized = {}
    for key in cases:
        row = calls[key]
        if not isinstance(row, dict) or set(row) != {"attention", "forecast"}:
            raise BlindReviewError("Each case requires Watch or Pass and a separate price-test call.")
        normalized[key] = decision.choices(row["attention"], row["forecast"])
    if sum(call["attention"] == "watch" for call in normalized.values()) != budget:
        raise BlindReviewError(f"Choose exactly {budget} to Watch.")
    return normalized


async def cutoff_case(replay):
    brief = await decision.read_brief(replay, None)
    report = await investigate_saved({"capture_sha256": brief["capture_sha256"], "sequence": brief["sequence"],
                                      "remove_update": False}, replay)
    fields = ("provider", "contract_id", "strike", "option_type", "expiry", "expiry_timestamp", "delta_gex")
    return {"brief": brief, "net_gex_delta": report["net_gex_delta"],
            "contributions": [{f: row[f] for f in fields} for row in report["contributions"]]}


def score(rows, picks):
    result = dict(selected=len(picks), caught=0, passed_tests=0, selected_no_test=0,
                  selected_unscored=0, passed_unscored=0)
    for key, row in rows.items():
        actual = row["outcome"]["actual"]
        watched = key in picks
        if actual == "tests":
            result["caught" if watched else "passed_tests"] += 1
        elif actual is None:
            result["selected_unscored" if watched else "passed_unscored"] += 1
        elif watched:
            result["selected_no_test"] += 1
    return result


class WatchScorecard:
    def __init__(self, paths, *, symbol="ES"):
        if symbol not in decision.MARKETS:
            raise BlindReviewError("Choose ES or NQ for this scorecard.")
        self.symbol = symbol
        self.paths = dict(paths)
        self.replays = {key: SavedReplay(path, key, symbol=symbol) for key, path in paths.items()}
        self.cases = {}
        self.budget = self.study_id = self.request = self.result = self.receipt_id = None

    def close(self):
        for replay in self.replays.values():
            replay.close()

    async def start(self, ids, budget):
        keys = selection(ids, budget, self.paths)
        if self.study_id:
            if self.budget == budget and keys == list(self.cases):
                return
            raise BlindReviewError("This study's cases and watch budget are already frozen.")
        cases = {}
        for key in keys:
            try:
                cases[key] = await cutoff_case(self.replays[key])
            except (ValueError, OSError) as exc:
                raise BlindReviewError(f"{self.symbol} capture {key[:12]} could not open a decision brief. {exc}") from exc
        self.cases, self.budget = cases, budget
        self.study_id = wind._sha({"budget": budget, "flips": {key: c["brief"]["sequence"] for key, c in cases.items()}})

    def restore(self, result, receipt_id):
        request = result["request"]
        self.budget = request["budget"]
        self.cases = {k: row["cutoff"] for k, row in result["cases"].items()}
        self.study_id = wind._sha({"budget": self.budget, "flips": request["sequences"]})
        self.request, self.result, self.receipt_id = request, result, receipt_id

    def capture_label(self, key):
        # Saved-data exports often reuse the same basename in different session folders.
        path = self.paths[key]
        for depth in range(1, len(path.parts)):
            suffix = path.parts[-depth:]
            if all(other == key or candidate.parts[-depth:] != suffix for other, candidate in self.paths.items()):
                return "/".join(suffix)
        return path.name

    def status(self):
        stage = "revealed" if self.result else "committed" if self.request else "blind" if self.cases else "setup"
        return {"stage": stage, "symbol": self.symbol, "captures": [{"id": key, "name": self.capture_label(key)} for key in self.paths],
                "budget": self.budget, "study_id": self.study_id, "cases": {} if self.result else self.cases,
                "committed_calls": self.request["calls"] if self.request else None,
                "result": self.result, "receipt_id": self.receipt_id}

    async def submit(self, study_id, calls, *, stamp=None):
        if not self.cases or study_id != self.study_id:
            raise BlindReviewError("Open the matching frozen study before submitting calls.")
        calls = validate_calls(calls, self.cases, self.budget)
        if self.request is None:
            self.request = {"schema": wind.REQUEST_SCHEMA, "operation": OPERATION, "symbol": self.symbol,
                            "budget": self.budget, "sequences": {k: v["brief"]["sequence"] for k, v in self.cases.items()},
                            "calls": calls, "committed_at": stamp or datetime.now(timezone.utc).isoformat()}
        elif calls != self.request["calls"]:
            raise BlindReviewError("All calls have already been committed.")
        if self.result:
            return self.result
        closest = set(sorted(self.cases, key=lambda k: (abs(self.cases[k]["brief"]["distance_ticks"]), k))[:self.budget])
        watches = {key for key, call in calls.items() if call["attention"] == "watch"}
        rows = {}
        for key, case in self.cases.items():
            outcome = await decision.observe_prices(self.replays[key], case["brief"])
            rows[key] = {"closest_wall": key in closest, "call": calls[key], "cutoff": case, "outcome": outcome}
        identity = calculation_identity()
        scored = [r for r in rows.values() if r["outcome"]["actual"] is not None]
        result = {"schema": "gex-terminal.wind-tunnel.watch-scorecard.v1", "version": wind.VERSION,
                  "request": self.request, "request_sha256": wind._sha(self.request),
                  "calculation": identity, "calculation_fingerprint": wind._sha(identity),
                  "baseline": "smallest_absolute_distance_ticks_then_capture_sha256", "cases": rows,
                  "operator": score(rows, watches), "closest": score(rows, closest),
                  "forecast_correct": sum(r["call"]["forecast"] == r["outcome"]["actual"] for r in scored),
                  "forecast_scored": len(scored), "unscored": len(rows) - len(scored)}
        result["result_sha256"] = wind._sha(result)
        self.result = result
        return result


async def reproduce(request, paths):
    fields = {"schema", "operation", "symbol", "budget", "sequences", "calls", "committed_at"}
    if (not isinstance(request, dict) or set(request) != fields or request["schema"] != wind.REQUEST_SCHEMA
            or request["operation"] != OPERATION or request["symbol"] not in decision.MARKETS or not isinstance(paths, dict)
            or not isinstance(request["sequences"], dict) or set(request["sequences"]) != set(paths)
            or any(type(seq) is not int or seq < 1 for seq in request["sequences"].values())):
        raise BlindReviewError("Reopen this scorecard with its original saved captures and flips.")
    try:
        stamp = datetime.fromisoformat(request["committed_at"])
        if stamp.utcoffset() != timedelta(0):
            raise ValueError
    except (TypeError, ValueError) as exc:
        raise BlindReviewError("The receipt requires a UTC commitment timestamp.") from exc
    study = WatchScorecard(paths, symbol=request["symbol"])
    try:
        await study.start(list(paths), request["budget"])
        if any(case["brief"]["sequence"] != request["sequences"][key] for key, case in study.cases.items()):
            raise BlindReviewError("The original study flip could not be reproduced.")
        return await study.submit(study.study_id, request["calls"], stamp=request["committed_at"])
    finally:
        study.close()

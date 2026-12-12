"""A chart-first Watch with two durable commitments and one fixed observation rule."""

from datetime import datetime, timedelta, timezone
import hashlib
from importlib.resources import files
from itertools import count
import math
import os
from pathlib import Path
import secrets
import tempfile

from aiohttp import web

from . import wind_tunnel
from .session_capture import CapturedSessionWriter
from .wind_tunnel_server import (
    ID_PATTERN, ReceiptError, canonical_bytes, digest, read_body, run_bounded,
)
from .wind_tunnel_sources import saved_capture_digest


SCHEMA = "gex-terminal.personal-baseline.v1"
RULE = {"minutes": 30, "tick": 0.25, "tolerance_ticks": 1, "max_gap_seconds": 300}
DEMO_TIME = "2026-10-12T07:00"
MAX_OPEN = 8


def identity():
    current = wind_tunnel.calculation_identity()
    for name in ("personal_baseline.py", "price_levels.py", "baseline_replay.py",
                 "wind_tunnel_saved_replay.py", "wind_tunnel_blind_replay.py",
                 "wind_tunnel_decision_brief.py", "wind_tunnel_level_watchlist.py"):
        data = files("gex_terminal").joinpath(name).read_bytes()
        current["implementation"][name] = hashlib.sha256(data).hexdigest()
    return current


async def demo(path):
    """Deterministic, identified, synthetic ES session. No market data requests."""
    anchor = datetime(2026, 10, 12, 14, tzinfo=timezone.utc)
    ticks = count()
    clock = [anchor - timedelta(minutes=30)]
    writer = CapturedSessionWriter(
        path, source={"provider": "replay", "mode": "replay", "symbol": "ES", "synthetic": True},
        model_inputs={"days_to_expiry": .01, "risk_free_rate": .045,
                      "contract_multiplier": 50, "expiry_filter": "all"},
        clock=lambda: clock[0], monotonic_ns=lambda: next(ticks) * 1_000_000_000)
    base = {"schema_version": 2, "provider": "synthetic", "symbol": "ES"}
    await writer.start()
    try:
        for minute in range(-30, 31):
            clock[0] = anchor + timedelta(minutes=minute)
            stamp = clock[0].isoformat()
            movement = (minute // 4 + (minute % 7) - 1 if minute < 0 else minute // 2 - 2)
            await writer.append({**base, "type": "underlying_tick", "contract_id": "ESZ6",
                                 "price": 5000 + movement * .25, "event_time": stamp})
            if minute == -1:
                for side, strike, quantity in (("P", 4995, 30), ("C", 5002.5, 90)):
                    await writer.append({
                        **base, "type": "options_volume_tick", "event_time": stamp,
                        "contract_id": f"{side}-{strike}", "underlying_contract_id": "ESZ6",
                        "strike": strike, "option_type": side, "volume": quantity, "iv": .2,
                        "iv_source": "provider", "expiry": "2026-10-13",
                        "expiry_timestamp": "2026-10-13T20:00:00Z", "instrument_class": "futures_option",
                        "contract_multiplier": 50, "volume_semantics": "cumulative",
                        "position_source": "open_interest"})
        await writer.finalize()
    except BaseException:
        await writer.abort("practice session interrupted")
        raise
    return saved_capture_digest(path)


def pick(body):
    if set(body) != {"id", "price", "rationale"}:
        raise ReceiptError("Choose a Watch and explain your read.")
    price, reason = body["price"], body["rationale"]
    if (type(price) not in (int, float) or not 0 < price <= 1_000_000
            or not math.isfinite(price) or price % .25):
        raise ReceiptError("Use a positive quarter-point price up to 1,000,000.")
    if not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 240 or not reason.strip().isprintable():
        raise ReceiptError("Explain your Watch in 1 to 240 printable characters.")
    return {"price": float(price), "rationale": reason.strip()}


def read_lock(history, name):
    row = history._read(name, limit=8192)
    if row.get("sha256") != digest([name, row.get("data")]):
        raise ReceiptError("Stored commitment changed. Preserve the original workspace.")
    return row["data"]


def commit(history, key, stage, value):
    """First writer wins across tabs and processes. Identical retries are safe."""
    from .decision_ledger import check_capacity
    check_capacity(history, key)
    name = f"{stage}-{key}.json"
    try:
        history._write(name, {"data": value, "sha256": digest([name, value])}, create=True)
    except FileExistsError:
        return read_lock(history, name)
    return value


def choice_time():
    return datetime.now(timezone.utc).isoformat()


def record_name(key):
    if not isinstance(key, str) or not ID_PATTERN.fullmatch(key):
        raise ReceiptError("Choose a valid review.")
    return f"decision-{key}.json"


def validate_record(record):
    if not isinstance(record, dict) or not isinstance(record.get("chart"), dict):
        raise ReceiptError("Missing decision or chart.")
    fields = {"id", "schema", "capture_sha256", "chart", "calculation", "rule", "arm",
              "first", "final", "outcome", "sha256"}
    if record.get("arm") == "gamma":
        fields.add("evidence")
    if (set(record) != fields or record["arm"] not in ("chart", "gamma")
            or record["schema"] != SCHEMA or record["rule"] != RULE
            or record["sha256"] != digest({k: v for k, v in record.items() if k != "sha256"})
            or record["id"] != digest([record["capture_sha256"], record["chart"]["cutoff"]])):
        raise ReceiptError("Review identity changed. Preserve the original workspace.")
    previous = None
    for name in ("first", "final"):
        item = record[name]
        if not isinstance(item, dict) or set(item) != {"price", "rationale", "locked_at"}:
            raise ReceiptError("Incomplete decision.")
        pick({"id": record["id"], "price": item["price"], "rationale": item["rationale"]})
        stamp = datetime.fromisoformat(item["locked_at"])
        if stamp.utcoffset() != timedelta(0) or previous and stamp < previous:
            raise ReceiptError("Commitments require ordered UTC timestamps.")
        previous = stamp


def load_record(history, key):
    record = history._read(record_name(key), limit=2**20)
    validate_record(record)
    if record["id"] != key:
        raise ReceiptError("Review identity differs from the file.")
    return record


class Baselines:
    def __init__(self, history, catalog):
        self.history, self.catalog = history, catalog
        self.open = {}
        self.demo_dir = None
        self.demo_id = None

    def close(self):
        for model in self.open.values():
            model.close()
        self.open.clear()
        if self.demo_dir:
            self.demo_dir.cleanup()

    async def start(self, body):
        from .baseline_replay import prepare
        if set(body) != {"capture", "cutoff"} or not isinstance(body["cutoff"], str):
            raise ReceiptError("Choose one session and a Pacific cutoff.")
        source = body["capture"]
        cutoff = body["cutoff"]
        if source is None:
            if cutoff not in ("", DEMO_TIME):
                raise ReceiptError("The practice case has a fixed cutoff.")
            if self.demo_id is None:
                self.demo_dir = tempfile.TemporaryDirectory(prefix="gex-practice-")
                self.demo_id = await demo(Path(self.demo_dir.name) / "exercise.jsonl")
            symbol, path = "ES", Path(self.demo_dir.name) / "exercise.jsonl"
            source, cutoff = self.demo_id, DEMO_TIME
        elif isinstance(source, str) and source in self.catalog:
            symbol, path = self.catalog[source]
        else:
            raise ReceiptError("Select one of the registered captures.")
        try:
            model = await prepare(path, symbol, source, cutoff)
        except (ValueError, OSError) as exc:
            raise ReceiptError("Check the Pacific cutoff, capture identity, event order and available prices.") from exc
        key = digest([source, model.chart["cutoff"]])
        try:
            if record_name(key) in os.listdir(self.history.fd):
                return self.revealed(load_record(self.history, key))
            from .decision_ledger import check_capacity
            check_capacity(self.history, key)
            if key not in self.open:
                if len(self.open) >= MAX_OPEN:
                    raise ReceiptError("Complete a review before opening more cases.")
                model.source_id = source
                self.open[key] = model
            if f"final-{key}.json" in os.listdir(self.history.fd):
                locked = read_lock(self.history, f"final-{key}.json")["choice"]
                return await self.submit("final", {"id": key, "price": locked["price"],
                                                   "rationale": locked["rationale"]})
            return self.status(key)
        except BaseException:
            if self.open.get(key) is model:
                del self.open[key]
            raise
        finally:
            if self.open.get(key) is not model:
                model.close()

    def status(self, key):
        model = self.open[key]
        reply = {"id": key, "stage": "chart", "chart": model.chart}
        try:
            first = read_lock(self.history, "first-" + key + ".json")
        except FileNotFoundError:
            return reply
        if first["calculation"] != digest(identity()) or first["chart"] != digest(model.chart):
            raise ReceiptError("Resume this choice in the original build and environment.")
        reply.update(stage="second", arm=first["arm"], first=first["choice"])
        if first["arm"] == "gamma":
            reply["evidence"] = model.evidence
        return reply

    def revealed(self, record):
        return {**record, "stage": "revealed"}

    async def submit(self, action, body):
        choice = pick(body)
        key = body["id"]
        filename = record_name(key)
        if filename in os.listdir(self.history.fd):
            saved = load_record(self.history, key)
            if any(saved[action][field] != val for field, val in choice.items()):
                raise ReceiptError("That Watch is already locked.")
            return self.revealed(saved)
        if key not in self.open:
            raise ReceiptError("Reopen the original session at the same cutoff.")
        model = self.open[key]
        state = self.status(key)
        if action == "first":
            first = commit(self.history, key, "first", {
                "choice": {**choice, "locked_at": choice_time()}, "arm": secrets.choice(("chart", "gamma")),
                "calculation": digest(identity()), "chart": digest(model.chart)})
            if any(first["choice"][field] != val for field, val in choice.items()):
                raise ReceiptError("Your first Watch is already locked.")
            return self.status(key)
        if state["stage"] != "second":
            raise ReceiptError("Lock your chart-only plan first.")
        final = commit(self.history, key, "final", {
            "choice": {**choice, "locked_at": choice_time()}, "first": digest(state["first"])})
        if final["first"] != digest(state["first"]):
            raise ReceiptError("The second Watch belongs to a different first choice.")
        final = final["choice"]
        if any(final[field] != val for field, val in choice.items()):
            raise ReceiptError("Your final Watch is already locked.")
        first = state["first"]
        outcome = await evaluate_pair(model, first, final)
        state.pop("stage")
        record = {**state, "schema": SCHEMA, "capture_sha256": model.source_id, "rule": RULE,
                  "calculation": identity(), "final": final, "outcome": outcome}
        record["sha256"] = digest(record)
        validate_record(record)
        if len(canonical_bytes(record)) > 2**20:
            raise ReceiptError("Review is too large to preserve.")
        from .decision_ledger import check_capacity
        check_capacity(self.history, key, bytes_needed=len(canonical_bytes(record)))
        try:
            self.history._write(filename, record, create=True)
        except FileExistsError:
            if load_record(self.history, key) != record:
                raise ReceiptError("A different review already exists for this case.")
        self.open.pop(key).close()
        return self.revealed(record)


async def evaluate_pair(model, first, final):
    scores = {}

    async def score(price):
        if price not in scores:
            scores[price] = await model.evaluate(price)
        return scores[price]

    before, after = await score(first["price"]), await score(final["price"])
    a, b = before["actual"], after["actual"]
    delta = None if None in (a, b) else int(b == "tests") - int(a == "tests")
    outcome = {"first": before, "final": after, "delta": delta}
    candidates = {row["price"] for row in model.chart["levels"]} | {first["price"]}
    nearest = min(candidates, key=lambda x: (abs(x - model.chart["spot"]), x))
    outcome["closest"] = {"price": nearest, **await score(nearest)}
    return outcome


async def verify_record(record, capture=None):
    """Recalculate both choices. Integrity and deterministic replay are distinct."""
    from .baseline_replay import PACIFIC, prepare
    validate_record(record)
    if record["calculation"] != identity():
        raise ReceiptError("Use the original receipt, build and runtime.")
    chart = record["chart"]
    cutoff = datetime.fromisoformat(chart["cutoff"]).astimezone(PACIFIC).strftime("%Y-%m-%dT%H:%M")
    source = record["capture_sha256"]
    with tempfile.TemporaryDirectory(prefix="gex-verify-") as directory:
        if capture is None:
            capture = Path(directory) / "demo.jsonl"
            if await demo(capture) != source:
                raise ReceiptError("Specify the original capture with --capture.")
        case = await prepare(capture, chart["symbol"], source, cutoff)
        try:
            result = await evaluate_pair(case, record["first"], record["final"])
            if (case.chart != chart or result != record["outcome"] or
                    (record["arm"] == "gamma" and case.evidence != record.get("evidence"))):
                raise ReceiptError("Replay differs from the original review.")
        finally:
            case.close()
    return {"status": "verified", "sha256": record["sha256"],
            "scope": "Offline replay only. No claim about predictive value or participant behavior."}


def add_routes(app, history, catalog):
    cases = Baselines(history, catalog)

    async def review(request):
        body = await read_body(request)
        action = request.match_info["action"]

        async def process():
            if action == "start":
                return await cases.start(body)
            return await cases.submit(action, body)

        return await run_bounded(request, process, kind="investigation-timeline")

    async def receipt(request):
        record = load_record(history, request.match_info["key"])
        return web.Response(body=canonical_bytes(record), content_type="application/json",
                            headers={"Content-Disposition": 'attachment; filename="personal-baseline.json"'})

    async def cleanup(_):
        cases.close()

    app.router.add_post("/api/baseline/{action:start|first|final}", review)
    app.router.add_get("/api/baseline/receipt/{key}", receipt)
    app.on_cleanup.append(cleanup)

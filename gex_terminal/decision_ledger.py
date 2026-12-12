"""Read personal review receipts in place, keeping practice and saved observations separate."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
import re
from zoneinfo import ZoneInfo

from .contracts import market_timestamp_order_key
from .personal_baseline import load_record, pick, read_lock, record_name
from .wind_tunnel_server import ID_PATTERN, ReceiptError, canonical_bytes, digest

MAX_ENTRIES = 4096
MAX_DECISIONS = 1000
MAX_NOTES = 1000
MAX_BYTES = 128 * 1024 * 1024
PACIFIC = ZoneInfo("America/Los_Angeles")
CASE = re.compile(r"(decision|first|final)-([0-9a-f]{64})\.json")
JOURNAL = re.compile(r"journal-([0-9a-f]{64})-([0-9a-f]{64})\.json")
NOTE_SCHEMA = "gex-terminal.review-note.v1"
BAD_ITEM = (OSError, ValueError, TypeError, KeyError, OverflowError, AttributeError, RecursionError)


def _inventory(history):
    """Bound the scan before decoding any user artifacts. Never silently return a prefix."""
    history.check_root()
    cases, notes = {}, []
    count = size = invalid = 0
    with os.scandir(history.fd) as entries:
        for item in entries:
            count += 1
            if count > MAX_ENTRIES:
                raise ReceiptError("Workspace exceeds its inventory limit. Preserve it before starting a new one.")
            name = item.name
            if match := CASE.fullmatch(name):
                cases.setdefault(match[2], set()).add(match[1])
            elif match := JOURNAL.fullmatch(name):
                notes.append((name, match[1], match[2]))
            elif name.startswith(("decision-", "first-", "final-", "journal-")):
                invalid += 1
                continue
            else:
                continue
            try:
                size += item.stat(follow_symlinks=False).st_size
            except FileNotFoundError:
                # The reader will account for an item lost during the scan.
                pass
    if len(cases) > MAX_DECISIONS or len(notes) > MAX_NOTES or size > MAX_BYTES:
        raise ReceiptError("Decision or note limit exceeded. Preserve this workspace before opening a new one.")
    return cases, notes, count, size, invalid


def check_capacity(history, key, *, bytes_needed=0):
    """Reserve the remaining lock and receipt names for a baseline case."""
    record_name(key)
    cases, _, count, size, _ = _inventory(history)
    kinds = cases.get(key, set())
    missing = set() if "decision" in kinds else {"first", "final", "decision"} - kinds
    lock_budget = 8192 * len(missing - {"decision"})
    if (key not in cases and len(cases) >= MAX_DECISIONS or count + len(missing) > MAX_ENTRIES
            or size + lock_budget + bytes_needed > MAX_BYTES):
        raise ReceiptError("Decision ledger is full. Preserve this workspace before opening a new one.")


def _utc(stamp):
    if not isinstance(stamp, str) or len(stamp) > 40:
        raise ReceiptError("Invalid timestamp.")
    parsed = datetime.fromisoformat(stamp)
    if parsed.utcoffset() != timedelta(0):
        raise ReceiptError("Expected a UTC timestamp.")
    return parsed


def _validate_locks(history, key, kinds, receipt):
    """Allow portable receipts alone. Existing locks must agree with each other and the receipt."""
    if "first" not in kinds:
        if "final" in kinds:
            raise ReceiptError("Missing first commitment.")
        return
    first = read_lock(history, f"first-{key}.json")
    choice = first["choice"]
    pick({"id": key, "price": choice["price"], "rationale": choice["rationale"]})
    stamp = _utc(choice["locked_at"])
    if (first["arm"] not in ("gamma", "chart") or not ID_PATTERN.fullmatch(first["chart"])
            or not ID_PATTERN.fullmatch(first["calculation"])):
        raise ReceiptError("Incomplete commitment.")
    if receipt is not None and (choice != receipt["first"] or first["arm"] != receipt["arm"]
            or first["chart"] != digest(receipt["chart"]) or first["calculation"] != digest(receipt["calculation"])
            or "final" not in kinds):
        raise ReceiptError("First commitment does not match this review.")
    if "final" in kinds:
        final = read_lock(history, f"final-{key}.json")
        last = final["choice"]
        pick({"id": key, "price": last["price"], "rationale": last["rationale"]})
        if (final["first"] != digest(choice) or _utc(last["locked_at"]) < stamp
                or receipt is not None and last != receipt["final"]):
            raise ReceiptError("Final commitment does not match this review.")


def _label(value, maximum=256):
    return isinstance(value, str) and 0 < len(value) <= maximum and value.isprintable() and bool(value.strip())


def _price(value):
    return type(value) in (int, float) and 0 < value <= 1e12


def _levels(items, *, chart):
    if not isinstance(items, list) or len(items) > 64:
        raise ReceiptError("Missing or oversized level list.")
    seen = set()
    for item in items:
        if (not isinstance(item, dict) or not _label(item.get("label")) or not _price(item.get("price"))
                or chart and (not _label(item.get("id")) or item["id"] in seen or item["price"] % .25)):
            raise ReceiptError("Invalid level in this review.")
        if chart:
            seen.add(item["id"])


def _validate_chart(chart, cutoff):
    points, unavailable = chart["prices"], chart["unavailable"]
    if (not isinstance(points, list) or not 1 <= len(points) <= 480
            or not isinstance(unavailable, list) or len(unavailable) > 64
            or not all(_label(item, 1024) for item in unavailable)
            or not _price(chart["spot"]) or not _label(chart["provider"]) or not _label(chart["contract"])
            or not _label(chart["price_basis"]) or cutoff.second or cutoff.microsecond
            or chart["provider"].strip().lower() == "synthetic" and not chart["synthetic"]):
        raise ReceiptError("Invalid price chart or source classification.")
    last = None
    for point in points:
        stamp = _utc(point["time"])
        if stamp > cutoff or last is not None and stamp < last or not _price(point["price"]):
            raise ReceiptError("Invalid observation in the chart prefix.")
        last = stamp
    if (cutoff - last).total_seconds() > 300 or points[-1]["price"] != chart["spot"]:
        raise ReceiptError("The chart spot does not match a recent observation.")
    _levels(chart["levels"], chart=True)


def _validate_results(record, cutoff):
    outcome, chart = record["outcome"], record["chart"]
    prices = {name: record[name]["price"] for name in ("first", "final")}
    candidates = {row["price"] for row in chart["levels"]} | {prices["first"]}
    prices["closest"] = min(candidates, key=lambda x: (abs(x - chart["spot"]), x))
    if not _price(outcome["closest"]["price"]) or prices["closest"] != outcome["closest"]["price"]:
        raise ReceiptError("The closest level is inconsistent with the chart.")
    target = cutoff + timedelta(minutes=30)
    by_price, window = {}, None
    for name, level in prices.items():
        result = outcome[name]
        actual, visit, reason = result["actual"], result["first_test"], result["reason"]
        count, gap = result["observations"], result["largest_gap_seconds"]
        if (_utc(result["target"]) != target or type(count) is not int or not 0 <= count <= 2_000_000
                or type(gap) not in (float, int) or not 0 <= gap <= 1800
                or actual not in ("tests", "no_test", None)
                or (not _label(reason, 1024) if actual is None else reason is not None or not count or gap > 300)):
            raise ReceiptError("Invalid coverage or result for the observation window.")
        if actual == "tests":
            _utc(visit["as_of"])
            if (not (cutoff, 0) < market_timestamp_order_key(visit["as_of"]) <= (target, 0)
                    or not _price(visit["price"]) or abs(level - visit["price"]) > .25
                    or type(visit["sequence"]) is not int or not 1 <= visit["sequence"] < 2_000_000):
                raise ReceiptError("Invalid price visit.")
        elif visit is not None:
            raise ReceiptError("An untested or unavailable level cannot have a visit.")
        coverage = (count, gap, reason)
        if window is not None and window != coverage:
            raise ReceiptError("All three watches require the same observation window.")
        window = coverage
        observation = (actual, visit)
        if by_price.setdefault(level, observation) != observation:
            raise ReceiptError("Conflicting results for identical levels.")


def _row(record):
    chart, outcome = record["chart"], record["outcome"]
    instant = _utc(chart["cutoff"])
    _validate_chart(chart, instant)
    _validate_results(record, instant)
    cutoff = instant.astimezone(PACIFIC)
    session_day = cutoff.date() + timedelta(days=int(cutoff.hour >= 15))
    first, final = record["first"]["price"], record["final"]["price"]
    before, after, nearest = (outcome[name]["actual"] for name in ("first", "final", "closest"))
    delta = None if None in (before, after) else int(after == "tests") - int(before == "tests")
    version = record["calculation"]["application_version"]
    if (chart["symbol"] not in ("ES", "NQ") or type(chart["synthetic"]) is not bool
            or not isinstance(chart["contract"], str) or not chart["contract"].strip() or len(chart["contract"]) > 256
            or not isinstance(version, str) or not 1 <= len(version) <= 64 or not ID_PATTERN.fullmatch(record["capture_sha256"])
            or any(value not in (None, "tests", "no_test") for value in (before, after, nearest))
            or type(outcome["delta"]) is not type(delta) or outcome["delta"] != delta
            or first == final and before != after):
        raise ReceiptError("Inconsistent decision inputs or outcome.")
    gamma = None
    if record["arm"] == "gamma":
        _levels(record["evidence"]["levels"], chart=False)
        if not _label(record["evidence"]["note"], 1024):
            raise ReceiptError("Missing gamma availability.")
        gamma = bool(record["evidence"]["levels"])
    return {"id": record["id"], "sha256": record["sha256"], "symbol": chart["symbol"],
            "synthetic": chart["synthetic"], "cutoff": chart["cutoff"], "session_day": session_day.isoformat(),
            "contract": chart["contract"], "arm": record["arm"], "first": first, "final": final,
            "first_actual": before, "final_actual": after, "delta": delta, "version": version,
            "closest_actual": nearest, "gamma_available": gamma, "notes": []}


def _text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 500 or not value.isprintable():
        raise ReceiptError("Use 1–500 printable characters for the note.")
    return value.strip()


def add_note(history, key, text):
    """Append a separate, immutable annotation bound to the exact reviewed receipt."""
    return restore_note(history, key, {"text": _text(text), "at": datetime.now(timezone.utc).isoformat()})


def restore_note(history, key, note):
    """Restore a previously exported timestamp without overwriting an existing entry."""
    if not isinstance(note, dict) or set(note) != {"at", "text"} or _text(note["text"]) != note["text"]:
        raise ReceiptError("Invalid review note.")
    try:
        _utc(note["at"])
    except (TypeError, ValueError) as exc:
        raise ReceiptError("Use the original UTC review note timestamp.") from exc
    record = load_record(history, key)
    cases, notes, count, size, _ = _inventory(history)
    _validate_locks(history, key, cases[key], record)
    _row(record)
    entry = {"schema": NOTE_SCHEMA, "id": key, "receipt": record["sha256"], **note}
    if len(notes) >= MAX_NOTES or count >= MAX_ENTRIES or size + len(canonical_bytes(entry)) > MAX_BYTES:
        raise ReceiptError("Review journal is full. Preserve this workspace before opening a new one.")
    history._write(f"journal-{key}-{digest(entry)}.json", entry, create=True)
    return note


def ledger(history):
    cases, notes, _, _, invalid = _inventory(history)
    index = {}
    pending = 0
    committed = {}
    for key, kinds in cases.items():
        try:
            receipt = load_record(history, key) if "decision" in kinds else None
            _validate_locks(history, key, kinds, receipt)
            if receipt is None:
                pending += 1
                continue
            row = _row(receipt)
            index[key] = row
            committed[key] = _utc(receipt["first"]["locked_at"])
        except BAD_ITEM:
            invalid += 1

    for name, key, checksum in sorted(notes):
        try:
            entry = history._read(name)
            row = index[key]
            if (set(entry) != {"schema", "id", "receipt", "at", "text"} or entry["schema"] != NOTE_SCHEMA
                    or entry["id"] != key or entry["receipt"] != row["sha256"] or digest(entry) != checksum):
                raise ReceiptError("Journal identity changed.")
            _utc(entry["at"])
            row["notes"].append({"text": _text(entry["text"]), "at": entry["at"]})
        except BAD_ITEM:
            invalid += 1

    # Assign eligibility before display filtering. A later visit to a familiar
    # session cannot become a first attempt by changing arm or time filters.
    seen = set()
    for key in sorted(index, key=lambda k: (committed[k], k)):
        row = index[key]
        row["notes"].sort(key=lambda n: _utc(n["at"]))
        group = row["symbol"], row["synthetic"], row["session_day"]
        row["duplicate"] = group in seen
        seen.add(group)
    rows = sorted(index.values(), key=lambda row: (_utc(row["cutoff"]), row["id"]), reverse=True)
    return {"rows": rows, "invalid": invalid, "pending": pending}


def summary(rows):
    """Describe distinct session results, preserving missing outcomes and source classes."""
    totals = {source: dict(distinct=0, duplicates=0, gains=0, losses=0, ties=0, unchanged=0, unknown=0, net=0)
              for source in ("saved", "synthetic")}
    for row in rows:
        group = totals["synthetic" if row["synthetic"] else "saved"]
        if row["duplicate"]:
            group["duplicates"] += 1
            continue
        group["distinct"] += 1
        delta = row["delta"]
        if delta is None:
            group["unknown"] += 1
            group["net"] = None
        elif row["first"] == row["final"]:
            group["unchanged"] += 1
        else:
            group[{-1: "losses", 0: "ties", 1: "gains"}[delta]] += 1
            if group["net"] is not None:
                group["net"] += delta
    return totals

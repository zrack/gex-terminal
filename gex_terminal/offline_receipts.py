"""Portable typed evidence. Never replace or recalculate an earlier file in place."""

from copy import deepcopy
from datetime import datetime, timezone
import math
import re

from .wind_tunnel_server import ReceiptError, canonical_bytes, digest


def require(condition, reason):
    if not condition:
        raise ReceiptError(reason)


def number(value, *, low=0, high=1e8):
    return type(value) in (int, float) and math.isfinite(value) and low <= value <= high


def stamp(value):
    require(isinstance(value, str), "A timestamp with UTC offset is required.")
    require(re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(?:Z|[+-]\d{2}:\d{2})", value),
            "Use ISO timestamps with explicit offsets and at most microsecond precision.")
    t = datetime.fromisoformat(value)
    require(t.tzinfo is not None, "An explicit UTC offset is required.")
    return t.astimezone(timezone.utc)


def seal(kind, inputs, result):
    body = deepcopy({"schema": "gex-terminal." + kind + ".v1", "inputs": inputs, "result": result})
    return {**body, "sha256": digest(body)}


def check(record, kind):
    require(isinstance(record, dict) and set(record) == {"schema", "inputs", "result", "sha256"}
            and record["schema"] == "gex-terminal." + kind + ".v1"
            and record["sha256"] == digest({k: v for k, v in record.items() if k != "sha256"}),
            "Unknown or damaged research receipt.")
    return record["inputs"]


def reproduce(record, rebuilt):
    require(canonical_bytes(record) == canonical_bytes(rebuilt), "Research result did not reproduce.")
    return rebuilt

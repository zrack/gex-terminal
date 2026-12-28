"""Outcome-free planning for one preset under the existing 12F bounds."""

import math

from . import paired_review
from .incremental import ARMS
from .offline_receipts import check, reproduce, require, seal


def governed(limits):
    """Preserve the frozen v1 scorer while enforcing floors on new studies."""
    require(isinstance(limits, dict), "Supply the study limits.")
    paired_review.validate_limits(limits)
    for name, base in paired_review.thresholds().items():
        require(limits[name] <= base if name == "max_half_width" else limits[name] >= base,
                "Study limits cannot weaken the registered defaults.")


def example():
    return {"limits": paired_review.thresholds(),
            "arms": {arm: {"assigned": 4200, "components": [1] * 3990} for arm in ARMS}}


def build(data):
    require(isinstance(data, dict) and set(data) == {"limits", "arms"}
            and isinstance(data["arms"], dict) and set(data["arms"]) == set(ARMS),
            "Plan all three arms for one preset.")
    limits = data["limits"]
    governed(limits)
    scale = 2 * math.log(40 * len(ARMS))
    target = limits["max_half_width"]
    arms, contrasts = {}, {}
    for arm, spec in data["arms"].items():
        require(isinstance(spec, dict) and set(spec) == {"assigned", "components"},
                "Supply assignments and sizes of scored reviewer/day components.")
        total, sizes = spec["assigned"], spec["components"]
        require(type(total) is int and 0 <= total <= 2**53 - 1 and isinstance(sizes, list)
                and all(type(v) is int and v > 0 for v in sizes) and sum(sizes) <= total,
                "Component sizes must be positive counts within the assigned population.")
        n = sum(sizes)
        effective = n*n / sum(v*v for v in sizes) if n else 0
        # Match the frozen scorer's evaluation order at exact custom boundaries.
        half = math.sqrt(scale * sum((v/n)**2 for v in sizes)) if n else None
        coverage = n/total if total else None
        arms[arm] = {"assigned": total, "scored": n, "coverage": coverage, "components": len(sizes),
                     "effective": effective, "half_width": half,
                     "feasible": n >= limits["min_per_arm"] and coverage >= limits["coverage"]
                     and half <= target}
    for left, right in zip(ARMS, ARMS[1:]):
        a, b = arms[left], arms[right]
        half = a["half_width"] + b["half_width"] if a["scored"] and b["scored"] else None
        contrasts[right + " minus " + left] = {
            "half_width": half, "feasible": a["feasible"] and b["feasible"] and half <= target}
    return seal("study-feasibility", data, {
        "balanced_min_effective_per_arm": math.ceil(4 * scale / target**2),
        "arms": arms, "contrasts": contrasts, "scope": "Planning assumptions only. No outcomes evaluated."})


def verify(record):
    return reproduce(record, build(check(record, "study-feasibility")))

"""12F.8 synthetic diagnostics. No study scores or method promotion."""

from itertools import permutations
from functools import lru_cache
import math
import random

from . import paired_review, study_feasibility
from .offline_receipts import check, reproduce, require, seal

METHODS = ("reference", "direct", "variance")
SCENARIOS = ("null", "benefit", "adverse", "heterogeneous", "hidden_link", "informative_missing")


def example():
    return {"origin": "synthetic", "design": "three-arm-block-stress-v1", "seed": 1208,
            "blocks": 600, "replicates": 64, "limits": paired_review.thresholds()}


@lru_cache(maxsize=128)
def reference_width(n):
    # Use the frozen scorer's summation order, including at custom thresholds.
    return 2 * math.sqrt(2 * math.log(120) * sum((3/(3*n))**2 for _ in range(n)))


def widths(n, variance):
    """Equal-sized independent blocks, two adjacent contrasts in [-2,2]."""
    # Two tails for each of two contrasts. Each candidate is evaluated alone.
    tail = .05 / 4
    return {"reference": reference_width(n),
            "direct": math.sqrt(8 * math.log(1/tail) / n),
            "variance": (math.sqrt(2 * variance * math.log(2/tail) / n)
                         + 28 * math.log(2/tail) / (3 * (n-1)))}


def randomization():
    """Exact sharp-null distribution for a synthetic diagonal response grid."""
    squares = {tuple((row[i]+col[j]) % 3 for i in range(3) for j in range(3))
               for row in permutations(range(3)) for col in permutations(range(3))}
    stats = []
    for square in squares:
        totals = [0, 0, 0]
        for i, arm in enumerate(square):
            totals[arm] += 1 if i//3 == i%3 else -1
        stats.append(max(abs(a-b) for a, b in zip(totals, totals[1:])))
    # An observed anti-diagonal Latin square puts all three gains in one arm.
    return {"squares": len(squares), "observed_max_absolute_contrast": 2,
            "exact_tail_fraction": stats.count(6) / len(stats),
            "precision_interval": None}


def stress(plan, scenario):
    """Simulate block-level arm means. A sign is shared by all three cases of an arm."""
    rng = random.Random(plan["seed"])
    n, repeats = plan["blocks"], plan["replicates"]
    offset = {"benefit": .2, "adverse": -.2}.get(scenario, 0)
    truth = (offset, offset)
    if scenario == "heterogeneous":
        truth = (-(n % 2)/n, (n % 2)/n)
    hits = dict.fromkeys(METHODS, 0)
    qualified = dict.fromkeys(METHODS, 0)
    coverage = 0
    for _ in range(repeats):
        sums, squares, kept = [0, 0], [0, 0], 0
        shared = 1 if rng.random() < .5 else -1
        for i in range(n):
            if scenario == "hidden_link":
                values = (-shared, shared, -shared)
            elif scenario == "heterogeneous":
                values = (0, 1 if i % 2 else -1, 0)
            else:
                values = tuple(1 if rng.random() < (.5 + j*offset/2) else -1 for j in range(3))
            if scenario == "informative_missing" and values[1] == 1 and rng.random() < .1:
                continue
            kept += 1
            for j in (0, 1):
                delta = values[j+1] - values[j]
                sums[j] += delta
                squares[j] += delta**2
        coverage += kept/n
        require(kept >= 2, "Insufficient simulated observations.")
        means = [s/kept for s in sums]
        bounds = [widths(kept, max(0, (q - s*s/kept)/(kept-1))) for s, q in zip(sums, squares)]
        for method in METHODS:
            hits[method] += all(abs(means[j]-truth[j]) <= bounds[j][method] for j in (0, 1))
            qualified[method] += (kept/n >= plan["limits"]["coverage"]
                                  and 3*kept >= plan["limits"]["min_per_arm"]
                                  and all(b[method] <= plan["limits"]["max_half_width"] for b in bounds))
    return {"assumptions_met": scenario in ("null", "benefit", "adverse"),
            "true_contrasts": list(truth), "mean_observed_fraction": coverage/repeats,
            "simultaneous_capture": {k: v/repeats for k, v in hits.items()},
            "fraction_meeting_numeric_floors_only": {k: v/repeats for k, v in qualified.items()}}


def build(data):
    require(set(data) == set(example()) and data["origin"] == "synthetic"
            and data["design"] == example()["design"] and type(data["seed"]) is int
            and type(data["blocks"]) is int and 30 <= data["blocks"] <= 10000
            and type(data["replicates"]) is int and 1 <= data["replicates"] <= 1000
            and data["blocks"]*data["replicates"] <= 500000, "Use bounded synthetic methods fixtures only.")
    study_feasibility.governed(data["limits"])
    target = data["limits"]["max_half_width"]
    required = math.ceil(8 * math.log(120) / target**2)
    candidates = {
        "direct": {"equal_block_minimum_for_width": math.ceil(8*math.log(80)/target**2),
                   "requires": "Independent bounded equal-weight block differences."},
        "variance": {"requires": "Independent identically distributed block differences and fixed sample size."},
        "randomization": {"requires": "Known assignment law, sharp null and no interference. No width guarantee."},
        "repeat_reviewers": {"requires": "Merge every linked block before estimating uncertainty.",
                             "effective_groups_one_common_reviewer": 1},
    }
    return seal("methods-review", data, {
        "reference_blocks_for_width": required,
        "minimum_scope": "Theoretical equal-block minima. Use actual scorer widths for boundary checks.",
        "randomization": randomization(),
        "candidates": {k: dict(v, adopted=False) for k, v in candidates.items()},
        "stress": {s: stress(data, s) for s in SCENARIOS}, "promotion_allowed": False,
        "scope": "Synthetic diagnostics only. No independent empirical methods approval."})


def verify(record):
    return reproduce(record, build(check(record, "methods-review")))

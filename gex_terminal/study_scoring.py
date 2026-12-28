"""One fixed analysis across all 12F v2 batches, including unknown outcomes."""

from collections import Counter

from . import incremental, paired_review, study_allocation, study_series as series
from .offline_receipts import reproduce, require
from .study_feasibility import governed
from .wind_tunnel_cli import read_artifact
from .wind_tunnel_server import MAX_JSON_BYTES, canonical_bytes, digest


def summarize(rows, limits):
    """Treat a randomized block and any linked blocks as one dependency group."""
    governed(limits)
    parent = {}

    def root(node):
        while parent.setdefault(node, node) != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    # Include all assignments, even when a missing score bridges two blocks.
    for row in rows:
        block = root(("block", row["block"]))
        for field in ("user", "day"):
            parent[root((field, row[field]))] = block

    # Give the frozen scorer the resulting shared identity on a private copy.
    # Original pseudonyms and market dates remain in the per-case receipts.
    linked = [{**r, "user": root(("block", r["block"]))} for r in rows]
    result = paired_review.summarize(linked, incremental.ARMS, limits)
    for arm, counts in result["arms"].items():
        subset = [r for r in linked if r["arm"] == arm]
        groups = Counter(r["user"] for r in subset if r["delta"] is not None)
        counts["effective"] = counts["scored"]**2 / sum(v*v for v in groups.values()) if groups else 0
        counts["unknown_reasons"] = dict(Counter(r.get("unknown") or "unscored"
                                                 for r in subset if r["delta"] is None))
    return result


async def rebuild(root):
    registration, first, assignment, last, closed = await study_allocation.finalized(root)
    plan = registration["inputs"]
    shared, scores, all_rows = {}, {}, []
    for (batch, cases), (number, paths) in zip(series.population(root, registration),
                                               series.files(root, "paths", plan), strict=True):
        require(batch == number and set(paths) == set(cases),
                "Supply every eligible case in its original batch. Use null for a missing path.")
        rows = {}
        for key, case in cases.items():
            info = case["preset"]["inputs"]
            identity = digest(paths[key])
            require(shared.setdefault(info["day"], identity) == identity,
                    "Conflicting observations for one shared ES session.")
            view = await study_allocation.chart(case, plan, key, first, assignment)
            row = incremental.score(case, view, first[key], last[key], paths[key])
            rows[key] = {**row, "block": case["block"]}
            all_rows.append(rows[key])
        scores[batch] = series.receipt("scores", {"final": closed["sha256"], "batch": batch,
                                                  "paths": digest(paths)}, {"rows": rows})
    totals = registration["result"]
    require(len(all_rows) == totals["eligible"] == plan["registered"] - len(totals["exclusions"]),
            "Unreconciled registered population.")
    report = series.receipt("report", {
        "registration": registration["sha256"], "final": closed["sha256"],
        "batches": {k: v["sha256"] for k, v in scores.items()}}, {
            "study_id": plan["study_id"], "origin": plan["origin"], "preset": plan["preset"],
            "limits": plan["limits"], "registered": plan["registered"], "assigned": len(all_rows),
            "excluded": dict(Counter(totals["exclusions"].values())),
            "dependencies": ["reviewer", "ES date", "randomized block"],
            **summarize(all_rows, plan["limits"]),
            "scope": "Observed visits only. No authorization for empirical, execution or commercial claims."})
    return report, scores


async def score(root):
    if (root / "report.json").exists() or any(root.glob("scores-*.json")):
        raise FileExistsError
    report, scores = await rebuild(root)
    require(all(len(canonical_bytes(item)) < MAX_JSON_BYTES for item in [report, *scores.values()]),
            "An output exceeds the 32 MiB replay limit.")
    for batch, receipt in scores.items():
        series.save(root / f"scores-{batch}.json", receipt)
    series.save(root / "report.json", report)
    return report


async def verify(root):
    original = read_artifact(root / "report.json")
    report, scores = await rebuild(root)
    for batch, saved in series.files(root, "scores", {"batch_count": len(scores)}):
        reproduce(saved, scores[batch])
    return reproduce(original, report)

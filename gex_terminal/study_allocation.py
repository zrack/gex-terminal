"""Reproducible private block assignments and globally locked reviewer views."""

from collections import defaultdict

from . import incremental, study_series as series
from .offline_receipts import reproduce, require, stamp
from .wind_tunnel_cli import read_artifact
from .wind_tunnel_server import digest


def allocate(plan, eligible):
    """Randomize row, column and arm labels of a three by three Latin square."""
    blocks = defaultdict(dict)
    for key, row in eligible.items():
        blocks[row["block"]][key] = row
    assignment = {}
    for block, rows in blocks.items():
        def shuffled(label, values):
            return sorted(set(values), key=lambda v: digest([plan["seed"], block, label, v]))
        users = shuffled("reviewers", (r["user"] for r in rows.values()))
        days = shuffled("dates", (r["day"] for r in rows.values()))
        arms = shuffled("arms", incremental.ARMS)
        require(len(users) == len(days) == 3 and len(rows) == 9, "Incomplete allocation block.")
        for key, row in rows.items():
            assignment[key] = arms[(users.index(row["user"]) + days.index(row["day"])) % 3]
    return assignment


def decisions(root, plan, eligible, phase, after):
    grouped = defaultdict(set)
    for key, row in eligible.items():
        grouped[row["batch"]].add(key)
    choices, batches = {}, {}
    for batch, data in series.files(root, phase, plan):
        require(set(data) == grouped[batch], "Supply one Watch per eligible case in its registered batch.")
        choices.update(data)
        batches[batch] = digest(data)
    incremental.validate_intervals({"cases": eligible, "seconds": plan["seconds"]}, choices, after=after)
    return choices, batches


async def chart(case, plan, key, first=None, assignment=None):
    view = incremental.price_chart(case, plan["seconds"])
    if first is not None:
        await incremental.second_chart(view, case, assignment[key], case["evidence"],
                                       first[key]["price"], plan["origin"])
    return view


async def prepare(root):
    registration, roster = await series.registered(root)
    plan = registration["inputs"]
    eligible = {k: row for k, row in roster.items() if k not in registration["result"]["exclusions"]}
    require(eligible, "No complete eligible blocks.")
    first, batches = decisions(root, plan, eligible, "first", None)
    last = max(stamp(c["locked_at"]) for c in first.values())
    assignment = allocate(plan, eligible)
    shown = {}
    for batch, cases in series.population(root, registration):
        views = {}
        for key, case in cases.items():
            require(stamp(first[key]["opened_at"]) >= stamp(case["preset"]["result"]["cutoff"]),
                    "Review clock precedes the case cutoff.")
            views[key] = await chart(case, plan, key, first, assignment)
        shown[batch] = digest(views)
    record = series.receipt("lock", {"registration": registration["sha256"], "batches": batches},
                            {"assignment": assignment, "last_first_lock": last.isoformat(), "views": shown})
    return registration, eligible, first, record


async def lock(root):
    *_, record = await prepare(root)
    series.save(root / "lock.json", record)
    return record


async def locked(root):
    record = read_artifact(root / "lock.json")
    state = await prepare(root)
    reproduce(record, state[-1])
    return state


async def view(root, reviewer, *, second):
    if second:
        registration, _, first, record = await locked(root)
        assignment = record["result"]["assignment"]
    else:
        registration, _ = await series.registered(root)
        first = assignment = None
    views = {}
    for _, cases in series.population(root, registration):
        for key, case in cases.items():
            if case["user"] == reviewer:
                views[key] = await chart(case, registration["inputs"], key, first, assignment)
    require(views, "Select one eligible reviewer with --reviewer.")
    return views


async def closing(root):
    registration, eligible, first, record = await locked(root)
    final_choices, batches = decisions(root, registration["inputs"], eligible, "final",
                                       stamp(record["result"]["last_first_lock"]))
    closed = series.receipt("final", {"lock": record["sha256"], "batches": batches}, {"locked": len(eligible)})
    return registration, first, record["result"]["assignment"], final_choices, closed


async def final(root):
    *_, record = await closing(root)
    series.save(root / "final.json", record)
    return record


async def finalized(root):
    record = read_artifact(root / "final.json")
    state = await closing(root)
    reproduce(record, state[-1])
    return state

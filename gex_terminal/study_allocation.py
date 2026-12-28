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


async def prepare(root, *, closeout=False):
    registration, roster = await series.registered(root, closeout=closeout)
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


async def locked(root, *, closeout=False):
    record = read_artifact(root / "lock.json")
    state = await prepare(root, closeout=closeout)
    reproduce(record, state[-1])
    return state


async def reviewer_batches(root, *, second):
    if second:
        registration, _, first, record = await locked(root)
        assignment = record["result"]["assignment"]
    else:
        registration, _ = await series.registered(root)
        first = assignment = None
    for _, cases in series.population(root, registration):
        by_reviewer = defaultdict(dict)
        for key, case in cases.items():
            by_reviewer[case["user"]][key] = await chart(case, registration["inputs"], key, first, assignment)
        yield by_reviewer


async def view(root, reviewer, *, second):
    views = {}
    async for batch in reviewer_batches(root, second=second):
        views.update(batch.get(reviewer, {}))
        require(len(views) <= 1000, "Use the bounded directory export for this reviewer.")
    require(views, "Select one eligible reviewer with --reviewer.")
    return views


async def export(root, target, *, second):
    """One verification pass per round. Keep files private and batch bounded."""
    counts = defaultdict(int)
    started = False
    async for batch in reviewer_batches(root, second=second):
        if not started:
            target.mkdir(mode=0o700)
            started = True
        for user, charts in batch.items():
            folder = target / user
            if not counts[user]:
                folder.mkdir(mode=0o700)
            counts[user] += 1
            series.save(folder / f"{counts[user]:06d}.json", charts)
    require(counts, "No eligible reviewer views.")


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

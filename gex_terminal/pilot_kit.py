"""Frozen synthetic logistics rehearsal, separate from the earlier intake cohorts."""

from datetime import date, timedelta
from os import O_CREAT, O_EXCL, O_NOFOLLOW, O_WRONLY, fdopen, open as open_fd

from . import expected_move, study_presets, study_series
from .offline_receipts import check, reproduce, require, seal
from .wind_tunnel_cli import read_artifact
from .wind_tunnel_server import digest

EDITION = "es-review-practice-01"
CONSENT = """ES review practice | Information and consent | Preparation copy

Organizer, complete before use
Study contact and monitored address ______________________________
Authorized observers ___________________  Appointment and time zone ___________
Incentive or none, including early-stop terms ____________________________
Request removal by ____________  Delete all private copies by ____________

We are testing whether people can complete two rounds of a research exercise.
You will review three synthetic ES charts twice. Allow six minutes of chart
time plus setup, a break between rounds and a discussion. The organizer
will confirm the schedule before you decide. No trading or live data is
involved. We record choices, reasons, time, errors, help and completion.
Do not share credentials, account information, positions or personal files.
Share only the exercise window. You can pause, skip or stop without giving
a reason. Contact the organizer by the removal date to remove linked records.

Only the named team may access private records. Contact details, consent and
the link to your study code are kept separately from task notes. Deletion
covers messages, recordings, exports, study records and copies. Anonymous
totals may remain after the removal period. Keep a completed copy.

Choose separately. Blank means no. Written observation requires a Yes to
start. You may decline all optional items and participate with notes alone.
[ ] Yes  [ ] No   Observation, written notes and synthetic decision records
[ ] Yes  [ ] No   Audio for team review
[ ] Yes  [ ] No   Recording of the shared application window
[ ] Yes  [ ] No   ChatGPT/OpenAI analysis of de-identified written notes only
No cameras, automatic transcription, AI processing of recordings or full
transcripts, or publication of identifiable material.
Participant acknowledgement ________________  Date ____________
"""
TASK = """ES review practice | Participant task

Wait for the organizer to show one chart at a time. Tell them if you
recognize a session. In the first round choose one ES price to watch for
the next 30 minutes. Give a short reason. You have 60 seconds per chart.
Do this on three different sessions. Wait for the second appointment.

On each second look you have the same time. You may keep or change your
price. Give a reason either way. There is no preferred answer. Do not
consult other charts or other participants. Stop if the wrong person's
information appears. You can withdraw at any time.

Afterward describe where you needed help. Explain what you could conclude
if a price was observed near your chosen level and what remains unknown.
"""
ADMIN = """Organizer only | Synthetic rehearsal

Do not recruit or send these files on the strength of this kit. Before a
separately approved run, freeze the reviewed source, interpreter, wheel
digest, case roster and external protocol. The practice seed is public.
Use a new registration and private seed for any actual study. Confirm data
rights, consent terms, removal and deletion dates and operator permissions.

Keep signed consent, contact details and the ID key outside this folder.
Record a separate explicit yes before any optional activity. Only observation
is required. Offer notes alone. No camera or transcription. Check eligibility
and familiarity before assignment. Supervise one chart at a time for exactly
60 seconds. Show each reviewer only their own round. Keep all first and final
choices in the original registered batches. Wait for every first lock before
any reveal. Use series-stop on interruption and follow deletion requirements.

Log non-starts, help, timing, misunderstandings and exposure incidents.
A visit means a sampled price within one tick. It cannot demonstrate a
hold, fill, profit or advantage. Missing evidence stays unknown. Record
understanding before explaining the answer. Preserve all 30 slots. Do not
replace a dropout, remove adverse cases or report an effect from this pilot.
"""
PUBLIC = {"consent.txt": CONSENT, "task.txt": TASK}


def example():
    return {"edition": EDITION, "origin": "synthetic"}


def population():
    rows = {}
    for j in range(30):
        day = date(2026, 7, 6) + timedelta(days=7*(j//5)+j%5)
        prior = day - timedelta(days=3 if day.weekday() == 0 else 1)
        close = f"{prior}T20:00:00Z"
        raw = study_presets.example(day.isoformat())
        for tick in [*raw["prices"], raw["personal"]]:
            tick["price"] += 2*j
        prefix = study_presets.build(raw)
        cutoff = prefix["result"]["cutoff"]
        original = expected_move.build({
            **expected_move.example(), "sessions": [day.isoformat()], "calendar": "Synthetic single session",
            "prior_close": close, "anchor_at": close, "vol_at": close, "cutoff": close,
            "projection": expected_move.projection_input("ESU26", cutoff, prefix["result"]["spot"], 5970 + 2*j)})
        for i in range(3):
            rows[f"C{(37*(3*j+i))%90+1:08d}"] = {
                "user": f"R{3*(j//3)+i+1:08d}", "block": f"B{j//3+1:08d}", "preset": prefix,
                "familiar": False, "evidence": {"map": original, "synthetic_gamma": {
                    "contract": "ESU26", "at": cutoff, "wall": 6003 + 2*j}}}
    return rows


def build(data):
    require(data == example(), "Use the frozen practice edition.")
    materials = {"participant": PUBLIC, "organizer": ADMIN}
    plan = {**study_series.example_plan(), "study_id": EDITION, "protocol_sha256": digest(materials),
            "registered": 90, "batch_count": 1}
    return seal("pilot-kit", data, {"plan": plan, "population_sha256": digest(population()),
                                    "materials": materials, "enrollment_authorized": False})


def verify(record):
    return reproduce(record, build(check(record, "pilot-kit")))


def write(path, contents):
    with fdopen(open_fd(path, O_CREAT | O_WRONLY | O_EXCL | O_NOFOLLOW, 0o600), "wb") as stream:
        stream.write(contents.encode())


async def prepare(root):
    from .pilot_record import example as blank
    require(not any(root.iterdir()), "Select an empty private directory.")
    public, private = root / "participant", root / "private"
    for directory in (public, private):
        directory.mkdir(mode=0o700)
    for name, text in PUBLIC.items():
        write(public / name, text)
    write(private / "organizer.txt", ADMIN)
    kit = build(example())
    study_series.save(private / "kit.json", kit)
    study_series.save(private / "slots.json", blank())
    study_series.save(private / "plan.json", kit["result"]["plan"])
    study_series.save(private / "population-000001.json", population())
    await study_series.register(private)
    await inspect(root)


async def inspect(root):
    from .pilot_record import example as blank
    public, private = root / "participant", root / "private"
    require(all(not d.is_symlink() for d in (public, private))
            and {x.name for x in public.iterdir()} == set(PUBLIC), "Unexpected participant inventory.")
    for path, text in [(public / k, v) for k, v in PUBLIC.items()] + [(private / "organizer.txt", ADMIN)]:
        require(not path.is_symlink() and path.is_file() and path.stat().st_size == len(text.encode())
                and path.read_bytes() == text.encode(), "Study materials changed.")
    kit = verify(read_artifact(private / "kit.json"))
    reproduce(read_artifact(private / "slots.json"), blank())
    registration, _ = await study_series.registered(private)
    reproduce(registration["inputs"], kit["result"]["plan"])
    require(registration["result"]["batches"] == {"000001": kit["result"]["population_sha256"]}
            and registration["result"]["eligible"] == 90, "Practice cases changed.")

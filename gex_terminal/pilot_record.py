"""Pseudonymous preparation log. Never substitute for signed permission or decision locks."""

from collections import Counter

from . import pilot_kit
from .offline_receipts import check, reproduce, require, seal

PERMISSIONS = ("observation", "audio", "window", "notes_ai")
STATES = ("unfilled", "declined", "non-start", "withdrawn", "interrupted", "completed")


def example():
    return {"kit": pilot_kit.build(pilot_kit.example())["sha256"], "origin": "practice",
            "slots": {f"R{i:08d}": dict(state="unfilled", first=0, final=0, helped=False,
                                         understood=None, **dict.fromkeys(PERMISSIONS))
                      for i in range(1, 31)}}


def build(data):
    template = example()
    require(set(data) == set(template) and data["origin"] == "practice" and data["kit"] == template["kit"]
            and isinstance(data["slots"], dict) and data["slots"].keys() == template["slots"].keys(),
            "Use the unchanged 30-slot practice roster.")
    slots = data["slots"].values()
    for row in slots:
        require(isinstance(row, dict) and row.keys() == template["slots"]["R00000001"].keys()
                and row["state"] in STATES and type(row["helped"]) is bool
                and all(row[k] is None or type(row[k]) is bool for k in (*PERMISSIONS, "understood"))
                and type(row["first"]) is int and type(row["final"]) is int
                and 0 <= row["final"] <= row["first"] <= 3, "Invalid permission, disposition or count.")
        observed = row["observation"] is True
        if row["state"] in ("unfilled", "declined", "non-start"):
            require(not row["first"] and not row["helped"] and row["understood"] is None,
                    "No observation for an inactive slot.")
            if row["state"] != "non-start":
                require(not observed, "Observation conflicts with disposition.")
        else:
            require(observed, "Explicit observation consent required.")
        require(observed or not any(row[k] for k in PERMISSIONS[1:]), "Optional permissions require observation.")
        require((row["final"] == 3) == (row["state"] == "completed") or row["state"] == "withdrawn",
                "Reconcile completions.")
    require(not any(r["final"] for r in slots) or all(r["first"] == 3 for r in slots),
            "All first choices must precede second looks.")
    counts = Counter(r["state"] for r in slots)
    return seal("pilot-record", data, {"slots": 30, "dispositions": dict(counts), "completed": counts["completed"],
            "first_choices": sum(r["first"] for r in slots), "final_choices": sum(r["final"] for r in slots),
            "helped": sum(r["helped"] for r in slots), "understood": sum(r["understood"] is True for r in slots),
            "outcome_authorized": False, "scope": "Practice administration only. No participant evidence."})


def verify(record):
    return reproduce(record, build(check(record, "pilot-record")))

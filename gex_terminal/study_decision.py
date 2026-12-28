"""12F.9 reproducible decision for the frozen historical ES design only."""

from datetime import date, timedelta

from . import expected_move, history_audit, methods_review, pilot_kit, pilot_record, study_operations
from .offline_receipts import check, reproduce, require, seal, stamp

FIRST_ES = date(1997, 9, 9)
REVIEW_DATE = date(2026, 12, 28)
SOURCE = "https://www.cmegroup.com/media-room/historical-first-trade-dates"


def example():
    return {"as_of": REVIEW_DATE.isoformat(),
            "operations": study_operations.build(study_operations.example()),
            "kit": pilot_kit.build(pilot_kit.example()),
            "pilot": pilot_record.build(pilot_record.example()),
            "history": history_audit.build(history_audit.example()),
            "methods": methods_review.build(methods_review.example())}


def check_period(inventory):
    def check_day(day):
        require(FIRST_ES <= date.fromisoformat(day) <= REVIEW_DATE,
                "Historical evidence outside the frozen review period.")

    def check_time(instant):
        if instant is not None:
            check_day(stamp(instant).astimezone(expected_move.EASTERN).date().isoformat())

    for case in inventory["plan"]["inputs"]["cases"]:
        check_day(case["day"])
        for instant in inventory["availability"][case["id"]].values():
            check_time(instant)
        if case["map"] is not None:
            source = case["map"]["inputs"]
            for day in source["sessions"]:
                check_day(day)
            for field in ("prior_close", "cutoff", "anchor_at", "vol_at"):
                check_time(source.get(field))
            for field in ("as_of", "es_at", "spx_at"):
                check_time((source.get("projection") or {}).get(field))
    for day, record in inventory["sessions"].items():
        check_day(day)
        if record is not None:
            for instant in record["times"]:
                check_time(instant)


def build(data):
    require(set(data) == {"as_of", "operations", "kit", "pilot", "history", "methods"}
            and data["as_of"] == REVIEW_DATE.isoformat(), "Use the frozen ES review date and five receipts.")
    operations = study_operations.verify(data["operations"])
    kit = pilot_kit.verify(data["kit"])
    pilot = pilot_record.verify(data["pilot"])
    history = history_audit.verify(data["history"])
    check_period(history["inputs"])
    methods = methods_review.verify(data["methods"])
    plan = kit["result"]["plan"]
    options = operations["inputs"]
    require(pilot["inputs"]["kit"] == kit["sha256"] and options["seconds"] == plan["seconds"]
            and options["blocks"]*9 == plan["registered"]
            and options["limits"] == methods["inputs"]["limits"] == plan["limits"],
            "Match the pilot identity, sample, time and registered thresholds.")

    # A ceiling even if every weekday were licensed, complete and previously unseen.
    dates = sum((FIRST_ES+timedelta(days=i)).weekday() < 5 for i in range((REVIEW_DATE-FIRST_ES).days+1))
    ceiling = dates // 3
    width = methods_review.reference_width(ceiling)
    minimum = methods["result"]["reference_blocks_for_width"]
    require(width > plan["limits"]["max_half_width"] and ceiling < minimum,
            "The historical impossibility argument needs a new independent review.")
    return seal("study-decision", data, {
        "historical_design": "abandon", "confirmatory_study": "defer",
        "reason": "Even the ES weekday ceiling fails the frozen v2 precision requirement.",
        "first_es": FIRST_ES.isoformat(), "source": SOURCE, "weekday_ceiling": dates,
        "maximum_blocks": ceiling, "best_half_width": width, "limits": plan["limits"],
        "minimum_blocks": minimum, "minimum_cases": minimum*9,
        "required_distinct_dates": minimum*3, "required_distinct_reviewers": minimum*3,
        "minimum_chart_hours_at_pilot_budget": minimum*18*plan["seconds"]/3600,
        "practice": {"slots": pilot["result"]["slots"], "completed": pilot["result"]["completed"],
                     "first_lock_probability_assumption": operations["result"]["first_lock_probability"]},
        "calibration_inventory_only": {k: history["result"][k] for k in
                                       ("origin", "rights_blockers", "distinct_complete_dates")},
        "open_evidence": ["Owner and independent methods approval for any new protocol",
                          "Source rights, point-in-time eligibility and externally anchored untouched splits",
                          "Real recruitment, consent, independent observations and operational retention",
                          "Separate customer, provider, economics and execution evidence"],
        "authorizations": dict.fromkeys(("recruitment", "historical_evaluation", "live_collection",
                                         "predictive_claim", "execution_claim", "commercialization"), False)})


def verify(record):
    return reproduce(record, build(check(record, "study-decision")))

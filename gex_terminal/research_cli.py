"""Explicit offline file operations, separate from personal decision receipts."""

from inspect import isawaitable
from pathlib import Path

from . import (calibration, confluence, expected_move, history_audit, incremental, methods_review, model_agreement,
               paired_review, pilot_kit, pilot_record, reactions, study_allocation, study_decision, study_feasibility, study_operations, study_presets, study_scoring, study_series)
from .offline_receipts import require
from .wind_tunnel_server import MAX_JSON_BYTES, canonical_bytes, digest
from .wind_tunnel_cli import emit_artifact, read_artifact

EXPORTS = ("series-export-first", "series-export-second")
VIEWS = ("series-view", "series-reveal")
SERIES = {"pilot-prepare": pilot_kit.prepare, "verify-pilot-prepare": pilot_kit.inspect,
          "series-stop": study_operations.close, "verify-series-stop": study_operations.verify_close,
          "series-score": study_scoring.score, "verify-series-score": study_scoring.verify,
          "series-lock": study_allocation.lock, "series-final": study_allocation.final,
          "series-example": study_series.example, "series-register": study_series.register,
          "verify-series-register": study_series.registered}

TOOLS = {"study-decision": study_decision,
         "methods-review": methods_review,
         "history-audit": history_audit,
         "pilot-kit": pilot_kit, "pilot-record": pilot_record,
         "study-operations": study_operations,
         "study-feasibility": study_feasibility, "preset": study_presets, "map": expected_move, "agreement": model_agreement,
         "confluence": confluence, "calibration": calibration, "reaction": reactions,
         "paired": paired_review, "incremental": incremental}
PLANS = {"calibration": calibration, "paired": paired_review,
         "reaction": reactions, "incremental": incremental}
STAGES = {"study-first": (incremental.first, "plan", "choices"),
          "study-reveal": (incremental.reveal, "first", "evidence"),
          "study-final": (incremental.final, "reveal", "choices"),
          "incremental": (incremental.build, "final", "paths")}


def register(commands):
    cmd = commands.add_parser("research", help="Create or reopen offline research receipts.")
    cmd.add_argument("operation", choices=[*EXPORTS, *VIEWS, *SERIES, *TOOLS, *("verify-" + k for k in TOOLS),
                     *(k + "-plan" for k in PLANS), *sorted(set(STAGES).difference(TOOLS)), "study-view", "study-commitment"])
    cmd.add_argument("--input", type=Path, help="Local JSON, or a private directory for series operations.")
    cmd.add_argument("--reviewer", help="One registered pseudonym for study-view.")
    cmd.add_argument("--prior", type=Path, help="Previous locked incremental study stage.")
    cmd.add_argument("--template", action="store_true", help="Emit example inputs only.")
    cmd.add_argument("--output", type=Path, help="New private file, or a new directory for a series export.")


async def resolve(result):
    return await result if isawaitable(result) else result


async def run(args):
    op = args.operation
    require(args.reviewer is None or op in ("study-view", *VIEWS), "Only reviewer views accept --reviewer.")
    require(not args.prior or op in STAGES, "Only incremental study stages accept --prior.")
    if op in SERIES or op in VIEWS or op in EXPORTS:
        require(args.input and args.input.is_dir() and not args.input.is_symlink()
                and not args.template and (op in VIEWS or op in EXPORTS or not args.output),
                "Supply a private study directory via --input. Series files have fixed names.")
        if op in EXPORTS:
            require(args.output, "Choose a new private export directory via --output.")
            await study_allocation.export(args.input, args.output, second=op == "series-export-second")
            return 0
        if op in VIEWS:
            require(args.reviewer and args.output, "Specify --reviewer and a new --output file.")
            shown = await study_allocation.view(args.input, args.reviewer, second=op == "series-reveal")
            study_series.save(args.output, shown)
            return 0
        await SERIES[op](args.input)
        print("Study operation completed.")
        return 0
    if op == "study-commitment":
        require(args.input and not args.template, "Select the complete offline evidence file.")
        record = {"evidence_sha256": digest(read_artifact(args.input))}
    elif op == "study-view":
        require(args.input and not args.template, "Select the plan or assigned reveal.")
        record = await incremental.reviewer_view(read_artifact(args.input), args.reviewer)
    elif op.endswith("-plan"):
        module = PLANS[op.removesuffix("-plan")]
        if args.input:
            cfg = read_artifact(args.input)
        elif module is paired_review:
            cfg = paired_review.thresholds()
        elif module is incremental:
            stages = await incremental.example()
            cfg = stages["final"]["inputs"]["reveal"]["inputs"]["first"]["inputs"]["plan"]["inputs"]
        else:
            cfg = module.example()["plan"]["inputs"]
        record = cfg if args.template else module.register(cfg)
    elif op in STAGES and (args.prior or op != "incremental"):
        fn, previous, field = STAGES[op]
        require(args.input and args.prior and not args.template, "Supply the previous stage and new data.")
        record = await resolve(fn({previous: read_artifact(args.prior), field: read_artifact(args.input)}))
    else:
        tool = TOOLS[op.removeprefix("verify-")]
        if op.startswith("verify-"):
            require(args.input and not args.template, "Verification requires a receipt.")
            record = await resolve(tool.verify(read_artifact(args.input)))
        else:
            data = read_artifact(args.input) if args.input else await resolve(tool.example())
            record = data if args.template else await resolve(tool.build(data))
    require(len(canonical_bytes(record)) < MAX_JSON_BYTES, "Receipt exceeds the 32 MiB replay limit.")
    emit_artifact(record, args.output)
    return 0

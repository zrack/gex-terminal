"""Explicit offline file operations, separate from personal decision receipts."""

from inspect import isawaitable
from pathlib import Path

from . import confluence, expected_move, model_agreement, study_presets, paired_review, reactions, calibration
from .wind_tunnel_cli import emit_artifact, read_artifact

TOOLS = {"calibration": calibration, "reaction": reactions, "paired": paired_review, "preset": study_presets, "map": expected_move, "agreement": model_agreement, "confluence": confluence}


def register(commands):
    cmd = commands.add_parser("research", help="Create or reopen offline research receipts.")
    cmd.add_argument("operation", choices=["calibration-plan", "reaction-plan", "paired-plan", *TOOLS, *("verify-" + k for k in TOOLS)])
    cmd.add_argument("--input", type=Path, help="Local JSON. Omit to use the synthetic example.")
    cmd.add_argument("--template", action="store_true", help="Emit example inputs only.")
    cmd.add_argument("--output", type=Path, help="New private file. Defaults to stdout.")


async def resolve(result):
    return await result if isawaitable(result) else result


async def run(args):
    if args.operation in ("calibration-plan", "reaction-plan"):
        module = TOOLS[args.operation.removesuffix("-plan")]
        cfg = read_artifact(args.input) if args.input else module.example()["plan"]["inputs"]
        emit_artifact(cfg if args.template else module.register(cfg), args.output)
        return 0
    if args.operation == "paired-plan":
        limits = read_artifact(args.input) if args.input else paired_review.thresholds()
        emit_artifact(limits if args.template else paired_review.register(limits), args.output)
        return 0
    tool = TOOLS[args.operation.removeprefix("verify-")]
    if args.operation.startswith("verify-"):
        if not args.input or args.template:
            raise ValueError("Verification requires a receipt.")
        record = await resolve(tool.verify(read_artifact(args.input)))
    else:
        data = read_artifact(args.input) if args.input else await resolve(tool.example())
        record = data if args.template else await resolve(tool.build(data))
    emit_artifact(record, args.output)
    return 0

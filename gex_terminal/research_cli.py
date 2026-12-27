"""Explicit offline file operations, separate from personal decision receipts."""

from pathlib import Path

from . import expected_move, model_agreement
from .wind_tunnel_cli import emit_artifact, read_artifact


def register(commands):
    cmd = commands.add_parser("research", help="Create or reopen offline research receipts.")
    cmd.add_argument("operation", choices=("map", "verify-map", "agreement", "verify-agreement"))
    cmd.add_argument("--input", type=Path, help="Local JSON. Omit to use the synthetic example.")
    cmd.add_argument("--template", action="store_true", help="Emit example inputs only.")
    cmd.add_argument("--output", type=Path, help="New private file. Defaults to stdout.")


async def run(args):
    source = read_artifact(args.input) if args.input else None
    if args.operation.endswith("agreement"):
        if args.template:
            record = model_agreement.example()
        elif args.operation.startswith("verify"):
            record = await model_agreement.verify(source)
        else:
            record = await model_agreement.build(model_agreement.example() if source is None else source)
    elif args.template:
        record = expected_move.example()
    elif args.operation == "verify-map":
        record = expected_move.verify(source)
    else:
        record = expected_move.build(expected_move.example() if source is None else source)
    emit_artifact(record, args.output)
    return 0

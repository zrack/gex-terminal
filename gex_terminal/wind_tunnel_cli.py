"""Independent offline CLI for the Wind Tunnel; no ambient provider setup."""

from __future__ import annotations

import argparse
import asyncio
from contextlib import ExitStack
from contextvars import ContextVar
import json
import os
from pathlib import Path
import stat
import sys
from tempfile import TemporaryDirectory
import webbrowser

from .wind_tunnel_server import (
    BLIND_COMPARISON, BLIND_REVIEW, BLIND_SAVED_STUDY, BLIND_SAVED_STUDY_COMPARISON, BLIND_SESSION_COMPARISON, BLIND_STUDY,
    BLIND_STUDY_COMPARISON, DECISION_BRIEF, DECISION_COMPARISON, DECISION_SESSION_COMPARISON, MAX_JSON_BYTES, SCORECARD_COMPARISON, SCORECARD_SET_COMPARISON, TWO_PASS_SCORECARD, WATCH_SCORECARD,
    LEVEL_COMPARISON, LEVEL_SESSION_COMPARISON, LEVEL_WATCHLIST, SAVED_FLIP_COMPARISON, SAVED_INVESTIGATION_MARKETS, SAVED_SESSION_COMPARISON,
    ReceiptError, canonical_bytes, core_module, decode_json, operation_core,
    make_receipt, reproduce_receipt, start_server, validate_receipt,
)


def add_saved_capture_options(command: argparse.ArgumentParser, help_text: str) -> None:
    for symbol in ("ES", "NQ"):
        command.add_argument(f"--saved-{symbol.lower()}-capture", type=Path, action="append",
                             help=help_text.format(symbol=symbol))


def add_study_pair_options(command: argparse.ArgumentParser) -> None:
    for side in ("a", "b"):
        command.add_argument(f"--study-{side}-capture", type=Path, action="append",
                             help=f"Assign a saved capture to Set {side.upper()} in a scorecard or blind study comparison. Repeat for each capture.")


def capture_inputs(es: Path | list[Path] | None, nq: Path | list[Path] | None) -> list[tuple[str, Path]]:
    inputs = []
    for symbol, paths in (("ES", es), ("NQ", nq)):
        for path in (paths,) if isinstance(paths, Path) else (paths or ()):
            inputs.append((symbol, path))
    return inputs


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(prog="gex-terminal wind-tunnel",
                                     description="Explore bundled scenarios or an explicit frozen Terminal checkpoint in a local browser.")
    commands = result.add_subparsers(dest="command")
    from .research_cli import register
    register(commands)
    ledger = commands.add_parser("ledger", help="Summarize personal decisions or export a private JSON archive.")
    ledger.add_argument("--workspace", type=Path, default=Path("wind_tunnel_workspace"))
    ledger.add_argument("--output", type=Path, help="Write all completed decisions and notes to a new file.")
    restore = commands.add_parser("restore-ledger", help="Restore a decision archive into a new private workspace.")
    restore.add_argument("archive", type=Path)
    restore.add_argument("--workspace", type=Path, required=True)
    verify = commands.add_parser("verify-baseline", help="Reproduce both personal Watches from a decision record.")
    verify.add_argument("record", type=Path)
    verify.add_argument("--capture", type=Path, help="Original capture, omit for the built-in practice case.")
    hub = commands.add_parser("workspace", help="Choose a research mode and saved sessions in one local browser workspace.")
    hub.add_argument("--port", type=int, default=8765, help="Loopback port, 0 for automatic.")
    hub.add_argument("--no-browser", action="store_true", help="Print the launch URL without opening a browser.")
    hub.add_argument("--workspace", type=Path, default=Path("wind_tunnel_workspace"),
                     help="Empty or existing hub folder for preferences and per-mode receipts.")
    add_saved_capture_options(hub, "Register a completed {symbol} session in the picker. Repeat for additional sessions.")
    serve = commands.add_parser("serve", help="Open the local offline workbench (default command).")
    serve.add_argument("--port", type=int, default=8765, help="Loopback port; 0 selects a free port (default: 8765).")
    serve.add_argument("--no-browser", action="store_true", help="Print the local launch URL without opening a browser.")
    serve.add_argument("--workspace", type=Path,
                       help="Empty or owned research directory, separate from the application.")
    serve.add_argument("--checkpoint", type=Path,
                       help="Read one explicit local demo/replay checkpoint; the browser cannot select input paths.")
    serve.add_argument("--comparison-checkpoint", type=Path, action="append", default=[],
                       help="Add an explicit saved checkpoint to the source picker; repeat at most twice and use --checkpoint for the initial source.")
    add_saved_capture_options(serve, "Open a local {symbol} capture. Repeat to choose more captures.")
    add_study_pair_options(serve)
    serve.add_argument("--saved-capture-sha256", help=argparse.SUPPRESS)
    serve.add_argument("--comparison-capture-sha256", help=argparse.SUPPRESS)
    serve.add_argument("--comparison-workspace", type=Path, help=argparse.SUPPRESS)
    review_modes = serve.add_mutually_exclusive_group()
    review_modes.add_argument("--level-watchlist", action="store_true",
                              help="Choose one level per saved flip. Compare two saved flips side by side. Repeat the market flag for two ES or two NQ sessions.")
    review_modes.add_argument("--two-pass-scorecard", action="store_true",
                              help="Lock distance-only calls before reviewing GEX evidence. Use --study-a-capture and --study-b-capture to compare two sets.")
    review_modes.add_argument("--watch-scorecard", action="store_true",
                              help="Score a Watch budget against the closest walls. Supply saved markets or two sets with --study-a-capture and --study-b-capture.")
    review_modes.add_argument("--decision-brief", action="store_true",
                              help="Commit an attention decision and a 30-minute wall test forecast for a saved ES or NQ flip. Supply two distinct captures to compare, including two of the same market.")
    review_modes.add_argument("--blind-review", action="store_true",
                              help="Review flips from one or two distinct saved ES or NQ captures in one window.")
    review_modes.add_argument("--blind-study", action="store_true",
                              help="Open the synthetic study, saved market studies, or a comparison with both study capture flags.")
    serve.add_argument("--flip-sequence", type=int,
                       help="Choose the initial capture's exact flip sequence (ES when both markets are supplied).")
    serve.add_argument("--comparison-flip-sequence", type=int,
                       help="Choose the second capture's exact flip for decision briefs or Level Watchlists.")
    example = commands.add_parser("example", help="Calculate a bundled example and produce a portable receipt.")
    example.add_argument("name", choices=core_module().EXAMPLE_NAMES)
    example.add_argument("--output", type=Path, help="Write a new JSON file; otherwise print JSON.")
    for name, help_text in (("verify", "Verify receipt integrity and reproduce its exact result."),
                            ("reproduce", "Recalculate a portable receipt and report exact agreement.")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("receipt", type=Path)
        command.add_argument("--output", type=Path, help="Write a new JSON report; otherwise print JSON.")
        add_saved_capture_options(command, "Original local {symbol} capture. Repeat for each original {symbol} input.")
        add_study_pair_options(command)
    return result


def read_artifact(path: Path) -> dict:
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_JSON_BYTES:
            raise ReceiptError("Input must be a regular JSON file no larger than 32 MiB.")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            return decode_json(stream.read(MAX_JSON_BYTES + 1))
    finally:
        os.close(fd)


def emit_artifact(value: dict, output: Path | None):
    data = canonical_bytes(value) + b"\n"
    if output is None:
        print(data.decode("utf-8"), end="")
        return
    # Explicit file path only; never replace a prior result or follow a symlink.
    fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(data)
            stream.flush()
            os.fsync(fd)
    finally:
        os.close(fd)
    print("Wrote Wind Tunnel JSON artifact.")


def registered_capture_specs(captures, checkpoint, comparisons, primary_digest, comparison_digest):
    from .wind_tunnel_checkpoint import read_checkpoint

    if primary_digest is None:
        raise ReceiptError("A saved capture paired with a prebuilt checkpoint requires its registered digest.")
    primary = read_checkpoint(checkpoint)
    symbol = primary["source"]["symbol"]
    if symbol not in captures:
        raise ReceiptError("The primary checkpoint must match one of the selected capture markets.")
    specs = {symbol: (captures[symbol], primary_digest, primary["sha256"])}
    if len(captures) == 2:
        other = next(market for market in captures if market != symbol)
        matches = [artifact for path in comparisons if (artifact := read_checkpoint(path))["source"]["symbol"] == other]
        if len(matches) != 1 or comparison_digest is None:
            raise ReceiptError("The second saved capture needs its matching comparison checkpoint and registered digest.")
        specs[other] = (captures[other], comparison_digest, matches[0]["sha256"])
    elif comparison_digest is not None:
        raise ReceiptError("A comparison capture digest requires a second saved capture.")
    return specs


async def serve(workspace: Path, *, port: int, no_browser: bool, checkpoint: Path | None = None,
                comparison_checkpoints=(), saved_es_capture: Path | list[Path] | None = None,
                saved_nq_capture: Path | list[Path] | None = None, saved_capture_sha256: str | None = None,
                comparison_capture_sha256: str | None = None, comparison_workspace: Path | None = None) -> int:
    from .wind_tunnel_sources import checkpoint_core

    captures = capture_inputs(saved_es_capture, saved_nq_capture)
    symbols = {symbol for symbol, _ in captures}
    if len(captures) > 2:
        raise ReceiptError("Open at most two saved capture files per Wind Tunnel window.")
    if len({path.absolute() for _, path in captures}) != len(captures):
        raise ReceiptError("Choose two different saved captures.")
    if any(value is not None for value in (saved_capture_sha256, comparison_capture_sha256)) and (checkpoint is None or not captures):
        raise ReceiptError("A preverified capture digest requires both its saved checkpoint and capture.")
    if comparison_workspace is not None and symbols != {"ES", "NQ"}:
        raise ReceiptError("Per-market receipt workspaces require a saved ES capture and a saved NQ capture.")

    with ExitStack() as resources:
        saved_replays = {}
        if captures:
            from .wind_tunnel_saved_replay import SavedReplay
            if checkpoint is None:
                from .saved_workspace import prepare_saved_workspace
                directory = Path(resources.enter_context(TemporaryDirectory(prefix="gex-saved-replays-")))
                specs = []
                for index, (symbol, path) in enumerate(captures, start=1):
                    plan = await asyncio.to_thread(prepare_saved_workspace, path, symbol, directory / str(index))
                    registered_digest(path, plan["capture_sha256"])
                    prepared = Path(plan["checkpoint_path"])
                    if checkpoint is None:
                        checkpoint = prepared
                    else:
                        comparison_checkpoints = (*comparison_checkpoints, prepared)
                    specs.append((symbol, Path(plan["capture_path"]), plan["capture_sha256"], plan["checkpoint_sha256"]))
            else:
                if len(symbols) != len(captures):
                    raise ReceiptError("To compare two sessions of the same market, supply both capture files directly.")
                registered = registered_capture_specs(dict(captures), checkpoint, comparison_checkpoints,
                                                       saved_capture_sha256, comparison_capture_sha256)
                specs = [(symbol, *binding) for symbol, binding in registered.items()]
            if len({capture_digest for _, _, capture_digest, _ in specs}) != len(specs):
                raise ReceiptError("Choose two different saved captures.")
            for symbol, path, capture_digest, checkpoint_digest in specs:
                replay = SavedReplay(path, capture_digest, symbol=symbol)
                resources.callback(replay.close)
                saved_replays[checkpoint_digest] = replay

        core = checkpoint_core(checkpoint, comparison_checkpoints)
        if len(symbols) == 2:
            source = "saved ES and NQ replays."
        elif len(captures) == 2:
            source = f"two saved {captures[0][0]} replays."
        elif captures:
            source = f"a saved {captures[0][0]} replay."
        else:
            source = "a frozen Terminal checkpoint." if core is not None else "bundled synthetic data."
        await serve_window(workspace, port, no_browser, source, core=core, saved_replays=saved_replays,
                           comparison_workspace=comparison_workspace)
    return 0


# A workspace child runs the regular CLI lifecycle without printing a second
# capability or opening a browser on the server's behalf. Task-local binding
# leaves independent server launches untouched.
child_ready = ContextVar("wind_tunnel_child_ready", default=None)


def registered_digest(path, observed):
    """Pin lazy replays and reject changes during initial checkpoint preparation."""
    binding = child_ready.get()
    if binding is None:
        return observed
    expected = binding[1][path]
    if observed is not None and observed != expected:
        raise ReceiptError("The registered capture changed. Reopen the original session.")
    return expected


async def serve_window(workspace: Path, port: int, no_browser: bool, source: str, **options) -> None:
    runner, url = await start_server(workspace, port=port, **options)
    await wait_for_window(runner, url, no_browser, source)


async def wait_for_window(runner, url, no_browser, source):
    try:
        binding = child_ready.get()
        if binding is not None:
            binding[0].set_result(url)
            await asyncio.Event().wait()
        print("Wind Tunnel is running locally with " + source, flush=True)
        print(url, flush=True)
        print("Keep this terminal open. Press Ctrl+C to stop. Save receipts to preserve research.", flush=True)
        if not no_browser:
            try:
                opened = await asyncio.to_thread(webbrowser.open, url)
            except Exception:
                opened = False
            if not opened:
                print("Open the launch URL above in your browser.", flush=True)
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()


async def distinct_capture_digests(captures):
    from .wind_tunnel_sources import saved_capture_digest

    try:
        digests = [await asyncio.to_thread(saved_capture_digest, path) for _, path in captures]
    except (ValueError, OSError) as exc:
        raise ReceiptError("A supplied saved capture could not be read.") from exc
    if len(set(digests)) != len(captures):
        raise ReceiptError("Choose two different saved captures.")
    return digests


async def serve_level_watchlists(args) -> int:
    from .wind_tunnel_level_session_comparison import SIDES
    from .wind_tunnel_level_watchlist import LevelWatchlist
    from .wind_tunnel_saved_replay import SavedReplay

    captures = capture_inputs(args.saved_es_capture, args.saved_nq_capture)
    if (not 1 <= len(captures) <= 2 or args.checkpoint or args.comparison_checkpoint
            or any(v is not None for v in (args.comparison_workspace, args.saved_capture_sha256,
                                           args.comparison_capture_sha256))):
        raise ReceiptError("Choose one or two saved captures using --saved-es-capture or --saved-nq-capture.")
    if len({path.resolve() for _, path in captures}) != len(captures):
        raise ReceiptError("Choose different saved capture files.")
    sequences = (args.flip_sequence, args.comparison_flip_sequence)
    if any(seq is not None and seq < 1 for seq in sequences):
        raise ReceiptError("Choose a positive saved flip sequence.")
    if sequences[1] is not None and len(captures) != 2:
        raise ReceiptError("Supply two saved captures to select a second Watchlist flip.")

    symbols = [symbol for symbol, _ in captures]
    same_market = len(symbols) == 2 and symbols[0] == symbols[1]
    slots = SIDES if same_market else symbols
    digests = await distinct_capture_digests(captures) if same_market else [None] * len(captures)
    with ExitStack() as resources:
        watchlists = {}
        for slot, (symbol, path), sequence, digest in zip(slots, captures, sequences, digests):
            replay = SavedReplay(path, registered_digest(path, digest), symbol=symbol)
            resources.callback(replay.close)
            watchlists[slot] = LevelWatchlist(replay, sequence)
        source = f"two saved {symbols[0]} Level Watchlists." if same_market else f"a saved {' and '.join(symbols)} Level Watchlist."
        await serve_window(args.workspace or Path("wind_tunnel_watchlists"), args.port, args.no_browser,
                           source, level_watchlists=watchlists)
    return 0


async def serve_decision_brief(args) -> int:
    from .wind_tunnel_decision_brief import DecisionBrief
    from .wind_tunnel_decision_session_comparison import SIDES
    from .wind_tunnel_saved_replay import SavedReplay

    captures = capture_inputs(args.saved_es_capture, args.saved_nq_capture)
    if (not 1 <= len(captures) <= 2 or args.checkpoint or args.comparison_checkpoint
            or any(value is not None for value in (args.saved_capture_sha256, args.comparison_capture_sha256,
                                                   args.comparison_workspace))):
        raise ReceiptError("Choose one or two distinct saved ES or NQ captures for decision briefs.")
    if len({path.resolve() for _, path in captures}) != len(captures):
        raise ReceiptError("Choose two different saved captures.")
    sequences = (args.flip_sequence, args.comparison_flip_sequence)
    if any(seq is not None and seq < 1 for seq in sequences):
        raise ReceiptError("Choose a positive saved flip sequence.")
    if sequences[1] is not None and len(captures) != 2:
        raise ReceiptError("Choose two captures to select a comparison flip.")
    symbols = [symbol for symbol, _ in captures]
    same_market = len(captures) == 2 and symbols[0] == symbols[1]
    digests = await distinct_capture_digests(captures) if same_market else [None] * len(captures)
    with ExitStack() as resources:
        decisions = {}
        for index, (symbol, path) in enumerate(captures):
            replay = SavedReplay(path, registered_digest(path, digests[index]), symbol=symbol)
            resources.callback(replay.close)
            slot = SIDES[index] if same_market else symbol
            decisions[slot] = DecisionBrief(replay, sequences[index])
        if same_market:
            source = f"two saved {symbols[0]} decision briefs."
        elif len(captures) == 2:
            source = "saved ES and NQ decision briefs."
        else:
            source = f"a saved {symbols[0]} decision brief."
        await serve_window(args.workspace or Path("wind_tunnel_briefs"), args.port, args.no_browser,
                           source, decision_briefs=decisions)
    return 0


async def serve_blind_review(args) -> int:
    from .wind_tunnel_blind_review import BlindReview
    from .wind_tunnel_blind_session_comparison import SIDES
    from .wind_tunnel_saved_replay import SavedReplay

    captures = capture_inputs(args.saved_es_capture, args.saved_nq_capture)
    if (not 1 <= len(captures) <= 2 or args.checkpoint is not None
            or args.comparison_checkpoint or args.saved_capture_sha256 is not None
            or args.comparison_capture_sha256 is not None or args.comparison_workspace is not None):
        raise ReceiptError("Blind review requires one or two completed local captures using the saved capture flags.")
    if len({path.absolute() for _, path in captures}) != len(captures):
        raise ReceiptError("Choose two different saved captures.")
    if args.flip_sequence is not None and args.flip_sequence < 1:
        raise ReceiptError("Choose a positive saved flip sequence.")

    symbols = {symbol for symbol, _ in captures}
    same_market = len(captures) == 2 and len(symbols) == 1
    digests = await distinct_capture_digests(captures) if same_market else [None] * len(captures)

    with ExitStack() as resources:
        reviews = {}
        for index, (symbol, path) in enumerate(captures):
            replay = SavedReplay(path, registered_digest(path, digests[index]), symbol=symbol)
            resources.callback(replay.close)
            key = SIDES[index] if same_market else symbol
            reviews[key] = BlindReview(replay, sequence=args.flip_sequence if index == 0 else None)
        if same_market:
            source = f"two blind {captures[0][0]} replay reviews."
        elif len(reviews) == 2:
            source = "blind ES and NQ replay reviews."
        else:
            source = f"a blind {captures[0][0]} replay review."
        await serve_window(args.workspace or Path("wind_tunnel_reviews"), args.port, args.no_browser,
                           source, blind_reviews=reviews)
    return 0


async def serve_blind_study(args) -> int:
    from .wind_tunnel_blind_saved_study import SavedBlindStudy, SavedNQBlindStudy
    from .wind_tunnel_blind_study import BlindStudy

    if (args.comparison_checkpoint or any(value is not None for value in (
            args.checkpoint, args.saved_capture_sha256,
            args.comparison_capture_sha256, args.comparison_workspace, args.flip_sequence))):
        raise ReceiptError("Choose saved study captures or open the synthetic study without inputs.")
    captures = capture_inputs(args.saved_es_capture, args.saved_nq_capture)
    slots = study_pair_inputs(args)
    if slots is not None and captures:
        raise ReceiptError("Use either the Study A/B capture flags or the saved ES/NQ capture flags.")
    with ExitStack() as resources:
        if slots is not None:
            selected = await saved_study_pair_captures(slots)
            study_types = {"ES": SavedBlindStudy, "NQ": SavedNQBlindStudy}
            pair = {side: study_types[market](inputs) for side, (market, inputs) in selected.items()}
            for study in pair.values():
                resources.callback(study.close)
            await serve_window(args.workspace or Path("wind_tunnel_studies"), args.port, args.no_browser,
                               "a comparison of saved Blind Replay Studies.", blind_study_pair=pair)
            return 0

        studies = {}
        seen = set()
        for symbol, study_type in (("ES", SavedBlindStudy), ("NQ", SavedNQBlindStudy)):
            selected = [(market, path) for market, path in captures if market == symbol]
            if not selected:
                continue
            inputs = await saved_study_captures(selected, symbol)
            if not seen.isdisjoint(inputs):
                raise ReceiptError("Choose distinct capture files for the ES and NQ studies.")
            seen.update(inputs)
            studies[symbol] = study_type(inputs)
            resources.callback(studies[symbol].close)

        if len(studies) == 2:
            source = "saved ES and NQ Blind Replay Studies."
            options = {"blind_studies": studies}
        elif studies:
            symbol, study = next(iter(studies.items()))
            source = f"a saved {symbol} Blind Replay Study."
            options = {"blind_study": study}
        else:
            study = BlindStudy()
            resources.callback(study.close)
            source = "the synthetic ES Blind Replay Study."
            options = {"blind_study": study}
        await serve_window(args.workspace or Path("wind_tunnel_studies"), args.port, args.no_browser,
                           source, **options)
    return 0


async def saved_study_captures(captures: list[tuple[str, Path]], symbol: str, *, limit=None) -> dict[str, Path]:
    from .wind_tunnel_blind_saved_study import MAX_STUDY_CAPTURES
    from .wind_tunnel_sources import saved_capture_digest

    limit = MAX_STUDY_CAPTURES if limit is None else limit
    if not 1 <= len(captures) <= limit or any(market != symbol for market, _ in captures):
        raise ReceiptError(f"Use one to {limit} original {symbol} files with --saved-{symbol.lower()}-capture.")
    inputs = {}
    for index, (_, path) in enumerate(captures, start=1):
        path = path.expanduser().absolute()
        try:
            checksum = await asyncio.to_thread(saved_capture_digest, path)
        except (ValueError, OSError) as exc:
            raise ReceiptError(f"The saved {symbol} file for case {index} could not be read.") from exc
        registered_digest(path, checksum)
        if checksum in inputs:
            raise ReceiptError(f"Choose distinct saved {symbol} captures for the study.")
        inputs[checksum] = path
    return inputs


def study_pair_inputs(args) -> dict[str, list[Path]] | None:
    if args.study_a_capture or args.study_b_capture:
        return {"a": args.study_a_capture or [], "b": args.study_b_capture or []}
    return None


async def saved_study_pair_captures(slots: dict[str, list[Path]], *, scorecards=False) -> dict[str, tuple[str, dict[str, Path]]]:
    from .session_capture import verify_captured_session_file
    from .wind_tunnel_blind_saved_study import MAX_STUDY_CAPTURES
    from .wind_tunnel_watch_scorecard import MAX_CAPTURES

    minimum, limit = (2, MAX_CAPTURES) if scorecards else (1, MAX_STUDY_CAPTURES)
    if any(not minimum <= len(paths) <= limit for paths in slots.values()):
        raise ReceiptError(f"Use {minimum} to {limit} captures for each of --study-a-capture and --study-b-capture.")
    selected = {}
    seen = set()
    for side, paths in slots.items():
        inputs = {}
        market = None
        for index, path in enumerate(paths, start=1):
            path = path.expanduser().absolute()
            try:
                header, footer, stats = await asyncio.to_thread(verify_captured_session_file, path)
            except (ValueError, OSError) as exc:
                raise ReceiptError(f"Capture {index} for Study {side.upper()} could not be verified.") from exc
            source = header.get("source")
            symbol = source.get("symbol") if isinstance(source, dict) else None
            if symbol not in ("ES", "NQ") or header.get("normalized_contract") != "gex-terminal.normalized-message":
                raise ReceiptError(f"Study {side.upper()} requires completed, normalized ES or NQ captures.")
            if market is not None and market != symbol:
                raise ReceiptError(f"Study {side.upper()} must use captures from one market.")
            # Re-recording the same messages under another filename or capture
            # header must not expose the other scorecard's blind case.
            identity = (symbol, footer["message_sha256"]) if scorecards else footer["content_sha256"]
            if identity in seen:
                raise ReceiptError("Choose distinct captures within and across Study A and Study B.")
            seen.add(identity)
            inputs[stats["sha256"]] = path
            market = symbol
        selected[side] = (market, inputs)
    return selected


async def serve_scorecards(args) -> int:
    from .wind_tunnel_watch_scorecard import MAX_CAPTURES, WatchScorecard
    from .wind_tunnel_two_pass import TwoPassScorecard

    captures = capture_inputs(args.saved_es_capture, args.saved_nq_capture)
    slots = study_pair_inputs(args)
    if slots and captures:
        raise ReceiptError("Choose either Set A/B capture flags or saved ES/NQ capture flags.")
    if ((not captures and not slots) or args.checkpoint or args.comparison_checkpoint or args.flip_sequence is not None
            or args.saved_capture_sha256 or args.comparison_capture_sha256 or args.comparison_workspace):
        raise ReceiptError(f"Choose 2 to {MAX_CAPTURES} saved captures for each scorecard market.")
    if slots:
        selected = await saved_study_pair_captures(slots, scorecards=True)
    else:
        selected = {}
        for symbol in ("ES", "NQ"):
            group = [(market, path) for market, path in captures if market == symbol]
            if group:
                if not 2 <= len(group) <= MAX_CAPTURES:
                    raise ReceiptError(f"Choose 2 to {MAX_CAPTURES} distinct saved {symbol} captures.")
                selected[symbol] = (symbol, await saved_study_captures(group, symbol, limit=MAX_CAPTURES))

    scorecard = TwoPassScorecard if args.two_pass_scorecard else WatchScorecard
    studies = {}
    with ExitStack() as resources:
        for key, (symbol, paths) in selected.items():
            study = scorecard(paths, symbol=symbol)
            resources.callback(study.close)
            studies[key] = study
        options = ({"watch_scorecards": studies} if len(studies) > 1
                   else {"watch_scorecard": next(iter(studies.values()))})
        markets = " and ".join(f"Set {key.upper()} ({study.symbol})" if slots else study.symbol
                              for key, study in studies.items())
        mode = "two-pass" if args.two_pass_scorecard else "Watch/Pass"
        await serve_window(args.workspace or Path("wind_tunnel_scorecards"), args.port, args.no_browser,
                           f"saved {markets} sessions for the {mode} scorecard.", **options)
    return 0


async def run(args) -> int:
    if args.command == "research":
        from .research_cli import run as research
        return await research(args)
    if args.command == "restore-ledger":
        from .ledger_io import restore
        print(json.dumps(restore(read_artifact(args.archive), args.workspace)))
        return 0
    if args.command == "ledger":
        from .ledger_io import export_records, report
        from .workspace_history import History, OWNER
        if not (args.workspace.expanduser() / OWNER).is_file():
            raise ReceiptError("Choose an existing research workspace.")
        history = History(args.workspace)
        try:
            if args.output:
                emit_artifact(export_records(history), args.output)
            else:
                print(json.dumps(report(history), indent=2))
        finally:
            history.close()
        return 0
    if args.command == "verify-baseline":
        from .personal_baseline import verify_record
        print(json.dumps(await verify_record(read_artifact(args.record), args.capture)))
        return 0
    if args.command == "workspace":
        from .wind_tunnel_workspace import start_workspace

        captures = capture_inputs(args.saved_es_capture, args.saved_nq_capture)
        runner, url = await start_workspace(args.workspace, captures, port=args.port)
        await wait_for_window(runner, url, args.no_browser, "the unified research workspace.")
        return 0
    if args.command == "serve":
        if args.comparison_flip_sequence is not None and not (args.decision_brief or args.level_watchlist):
            raise ReceiptError("--comparison-flip-sequence requires two saved decision briefs or Level Watchlists.")
        if args.blind_study:
            return await serve_blind_study(args)
        if args.watch_scorecard or args.two_pass_scorecard:
            return await serve_scorecards(args)
        if study_pair_inputs(args) is not None:
            raise ReceiptError("--study-a-capture and --study-b-capture require --blind-study or a scorecard.")
        if args.level_watchlist:
            return await serve_level_watchlists(args)
        if args.decision_brief:
            return await serve_decision_brief(args)
        if args.blind_review:
            return await serve_blind_review(args)
        if args.flip_sequence is not None:
            raise ReceiptError("--flip-sequence requires --blind-review, --decision-brief or --level-watchlist.")
        options = {"port": args.port, "no_browser": args.no_browser}
        if args.checkpoint is not None:
            options["checkpoint"] = args.checkpoint
        if args.comparison_checkpoint:
            options["comparison_checkpoints"] = args.comparison_checkpoint
        if any(value is not None for value in (args.saved_es_capture, args.saved_nq_capture, args.saved_capture_sha256)):
            options.update(saved_es_capture=args.saved_es_capture, saved_nq_capture=args.saved_nq_capture,
                           saved_capture_sha256=args.saved_capture_sha256)
        if args.comparison_capture_sha256 is not None:
            options["comparison_capture_sha256"] = args.comparison_capture_sha256
        if args.comparison_workspace is not None:
            options["comparison_workspace"] = args.comparison_workspace
        return await serve(args.workspace or Path("wind_tunnel_research"), **options)
    if args.command == "example":
        example = core_module().examples(args.name)
        result = await make_receipt(example["title"], example["operation"], example["request"])
        emit_artifact(result, args.output)
        return 0
    receipt = validate_receipt(read_artifact(args.receipt))
    captures = capture_inputs(args.saved_es_capture, args.saved_nq_capture)
    kind = receipt["kind"]
    slots = study_pair_inputs(args)
    if kind in (BLIND_SAVED_STUDY_COMPARISON, SCORECARD_SET_COMPARISON):
        if slots is None or captures:
            raise ReceiptError("Reproduce this comparison with both original Study A and Study B capture sets.")
    elif slots is not None:
        raise ReceiptError("Use the Study A/B capture flags for a saved Study A/B comparison receipt.")
    if kind == BLIND_STUDY and captures:
        raise ReceiptError("Reproduce this study without capture flags. Its synthetic inputs are built in.")
    with ExitStack() as resources:
        sources = {}
        if kind in (SAVED_FLIP_COMPARISON, BLIND_COMPARISON, DECISION_COMPARISON, LEVEL_COMPARISON):
            from .wind_tunnel_saved_replay import SavedReplay
            if len(captures) != 2 or {symbol for symbol, _ in captures} != {"ES", "NQ"}:
                raise ReceiptError("Reproduce this comparison with both --saved-es-capture and --saved-nq-capture.")
            try:
                selection = operation_core(kind).normalize_request(receipt["request"])
            except ValueError as exc:
                raise ReceiptError(str(exc)) from exc
            replays = {}
            for symbol, path in captures:
                replay = SavedReplay(path, selection[symbol.lower()]["capture_sha256"], symbol=symbol)
                resources.callback(replay.close)
                replays[symbol] = replay
            sources["comparison_replays"] = replays
        elif kind in (SAVED_SESSION_COMPARISON, BLIND_SESSION_COMPARISON, DECISION_SESSION_COMPARISON, LEVEL_SESSION_COMPARISON):
            sources["session_replays"] = await comparison_receipt_replays(receipt, captures, resources)
        elif kind in (WATCH_SCORECARD, TWO_PASS_SCORECARD):
            from .wind_tunnel_decision_brief import MARKETS
            symbol = receipt["request"].get("symbol")
            if symbol not in MARKETS:
                raise ReceiptError("The scorecard receipt requires a saved ES or NQ market identity.")
            sources["study_captures"] = await saved_study_captures(captures, symbol, limit=operation_core(kind).MAX_CAPTURES)
        elif kind == BLIND_SAVED_STUDY:
            try:
                symbol = operation_core(kind).capture_market(receipt["request"])
            except ValueError as exc:
                raise ReceiptError(str(exc)) from exc
            sources["study_captures"] = await saved_study_captures(captures, symbol)
        elif kind in (BLIND_STUDY_COMPARISON, SCORECARD_COMPARISON):
            limit = operation_core(WATCH_SCORECARD).MAX_CAPTURES if kind == SCORECARD_COMPARISON else None
            sources["study_captures"] = {
                symbol: await saved_study_captures([(market, path) for market, path in captures if market == symbol], symbol, limit=limit)
                for symbol in ("ES", "NQ")
            }
        elif kind in (BLIND_SAVED_STUDY_COMPARISON, SCORECARD_SET_COMPARISON):
            selected = await saved_study_pair_captures(slots, scorecards=kind == SCORECARD_SET_COMPARISON)
            sources["study_captures"] = {side: inputs for side, (_, inputs) in selected.items()}
        elif captures or kind in (BLIND_REVIEW, DECISION_BRIEF, LEVEL_WATCHLIST):
            from .wind_tunnel_saved_replay import SavedReplay
            if kind in (LEVEL_WATCHLIST, DECISION_BRIEF):
                from .wind_tunnel_decision_brief import MARKETS

                field, label = ("case", "Level Watchlist") if kind == LEVEL_WATCHLIST else ("brief", "decision brief")
                case = receipt["result"].get(field)
                symbol = case.get("symbol") if isinstance(case, dict) else None
                if symbol not in MARKETS:
                    raise ReceiptError(f"The {label} receipt requires an ES or NQ source identity.")
                if len(captures) != 1 or captures[0][0] != symbol:
                    raise ReceiptError(f"Reproduce this {label} with its original --saved-{symbol.lower()}-capture.")
            elif kind == BLIND_REVIEW:
                flip = receipt["result"].get("flip")
                source = flip.get("source") if isinstance(flip, dict) else None
                symbol = source.get("symbol") if isinstance(source, dict) else None
                if symbol not in ("ES", "NQ"):
                    raise ReceiptError("The blind review receipt requires an ES or NQ source identity.")
                if len(captures) != 1 or captures[0][0] != symbol:
                    raise ReceiptError(f"Reproduce this review with its original --saved-{symbol.lower()}-capture.")
            else:
                symbol = SAVED_INVESTIGATION_MARKETS.get(kind)
                if len(captures) != 1 or captures[0][0] != symbol:
                    raise ReceiptError("Supply the single saved capture matching the investigation receipt's market.")
            replay = SavedReplay(captures[0][1], receipt["request"].get("capture_sha256"), symbol=symbol)
            resources.callback(replay.close)
            sources["saved_replay"] = replay
        result = await reproduce_receipt(receipt, **sources)
    emit_artifact(result, args.output)
    return 0 if result["status"] == "verified" else 1


async def comparison_receipt_replays(receipt, captures, resources):
    from .wind_tunnel_saved_replay import SavedReplay
    from .wind_tunnel_session_comparison import SIDES
    from .wind_tunnel_sources import saved_capture_digest

    if len(captures) != 2:
        raise ReceiptError("Supply both original capture files using the saved capture flags for their markets.")
    try:
        producer = operation_core(receipt["kind"])
        if receipt["kind"] in (BLIND_SESSION_COMPARISON, DECISION_SESSION_COMPARISON, LEVEL_SESSION_COMPARISON):
            expected = producer.capture_slots(receipt["request"])
        else:
            selection = producer.normalize_request(receipt["request"])
            expected = {(selection[side]["symbol"], selection[side]["capture_sha256"]): side for side in SIDES}
    except ValueError as exc:
        raise ReceiptError(str(exc)) from exc

    replays = {}
    for symbol, path in captures:
        try:
            checksum = await asyncio.to_thread(saved_capture_digest, path)
        except (ValueError, OSError) as exc:
            raise ReceiptError("A supplied saved capture could not be read for comparison verification.") from exc
        side = expected.pop((symbol, checksum), None)
        if side is None:
            raise ReceiptError("Each supplied capture must match a different receipt checksum and its market.")
        replay = SavedReplay(path, checksum, symbol=symbol)
        resources.callback(replay.close)
        replays[side] = replay
    return replays


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments or arguments[0].startswith("--") and arguments[0] not in ("--help",):
        arguments.insert(0, "serve")
    args = parser().parse_args(arguments)
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        print("Wind Tunnel stopped. Saved research remains in its workspace.")
        return 0
    except ReceiptError as exc:
        print(f"Wind Tunnel: {exc}", file=sys.stderr)
    except FileExistsError:
        print("Wind Tunnel: output already exists; choose a new file.", file=sys.stderr)
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        print("Wind Tunnel: invalid or unsupported input; inspect the command help.", file=sys.stderr)
    except OSError:
        print("Wind Tunnel: local file or port is unavailable; check the selected workspace, input and port.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

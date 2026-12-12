"""Private decision journal access, bounded export and fresh-directory restoration."""

from __future__ import annotations

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

from .decision_ledger import MAX_DECISIONS, MAX_NOTES, add_note, ledger, restore_note, summary
from .personal_baseline import load_record, record_name, validate_record
from .wind_tunnel_server import MAX_JSON_BYTES, ReceiptError, canonical_bytes, digest, read_body, run_bounded
from .workspace_history import History


SCHEMA = "gex-terminal.decision-ledger.v1"


def export_records(history):
    data = ledger(history)
    if data["invalid"]:
        raise ReceiptError("Some files failed validation. Preserve the workspace and resolve them before exporting.")
    records, size = [], 0
    for row in data["rows"]:
        receipt = load_record(history, row["id"])
        if receipt["sha256"] != row["sha256"]:
            raise ReceiptError("A decision changed during export. Retry in a quiet workspace.")
        entry = {"receipt": receipt, "notes": row["notes"]}
        size += len(canonical_bytes(entry))
        if size > MAX_JSON_BYTES:
            raise ReceiptError("Ledger exceeds 32 MiB. Back up the entire workspace directory instead.")
        records.append(entry)
    bundle = {"schema": SCHEMA, "records": records, "pending_excluded": data["pending"]}
    bundle["sha256"] = digest(bundle)
    if len(canonical_bytes(bundle)) >= MAX_JSON_BYTES:
        raise ReceiptError("Back up the entire workspace. The JSON export exceeds 32 MiB.")
    return bundle


def _restore_into(history, records):
    note_count = 0
    for entry in records:
        if not isinstance(entry, dict) or set(entry) != {"receipt", "notes"} or not isinstance(entry["notes"], list):
            raise ReceiptError("Malformed ledger entry.")
        receipt = entry["receipt"]
        validate_record(receipt)
        name = record_name(receipt["id"])
        payload = canonical_bytes(receipt)
        if len(payload) > 2**20:
            raise ReceiptError("A decision exceeds the record limit.")
        history._write(name, receipt, create=True)
        note_count += len(entry["notes"])
        if note_count > MAX_NOTES:
            raise ReceiptError("Too many journal notes.")
        for note in entry["notes"]:
            restore_note(history, receipt["id"], note)
    restored = export_records(history)
    if digest(restored["records"]) != digest(records):
        raise ReceiptError("Restored ledger does not reproduce the exported records.")


def restore(bundle, destination):
    """Validate in a disposable workspace, then create a new private directory exclusively."""
    if (not isinstance(bundle, dict) or set(bundle) != {"schema", "records", "pending_excluded", "sha256"}
            or bundle.get("schema") != SCHEMA or not isinstance(bundle["records"], list)
            or len(bundle["records"]) > MAX_DECISIONS
            or type(bundle["pending_excluded"]) is not int or bundle["pending_excluded"] < 0
            or digest({k: v for k, v in bundle.items() if k != "sha256"}) != bundle["sha256"]):
        raise ReceiptError("Ledger export failed its schema or integrity check.")
    destination = Path(destination).expanduser().absolute()
    if destination.exists() or destination.is_symlink():
        raise ReceiptError("Restore requires a new directory. Existing files were preserved.")
    with TemporaryDirectory(prefix=".ledger-check-", dir=destination.parent) as stage:
        scratch = History(stage)
        try:
            try:
                _restore_into(scratch, bundle["records"])
            except ReceiptError:
                raise
            except (TypeError, ValueError, KeyError, OverflowError, RecursionError, FileExistsError) as exc:
                raise ReceiptError("Invalid or duplicate archived decision or note.") from exc
            destination.mkdir(mode=0o700)
            target = History(destination)
            try:
                # Never accept file names from the archive. All staged files were
                # constructed locally using the decision and journal writers.
                for path in Path(stage).glob("*.json"):
                    if path.name.startswith("."):
                        continue
                    target._write(path.name, scratch._read(path.name, limit=2**20), create=True)
                if digest(export_records(target)["records"]) != digest(bundle["records"]):
                    raise ReceiptError("Restore incomplete. Preserve the original archive.")
            finally:
                target.close()
        finally:
            scratch.close()
    return {"restored": len(bundle["records"]), "pending_excluded": bundle["pending_excluded"]}


def report(history):
    data = ledger(history)
    totals = summary(data["rows"])
    for group in totals.values():
        if data["invalid"] or group["distinct"] == group["unknown"]:
            group["net"] = None
    return {"summary": totals, "invalid": data["invalid"], "pending": data["pending"],
            "scope": "Earliest first lock among completed decisions per market, session day and source class. "
                     "Observed visits only. No trading-performance claim."}


async def _local(operation, *args):
    # A cancelled client must not leave a worker using a closed workspace descriptor.
    task = asyncio.create_task(asyncio.to_thread(operation, *args))
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        await asyncio.gather(task, return_exceptions=True)
        raise


def add_routes(app, history):
    async def inventory(request):
        return await run_bounded(request, lambda: _local(ledger, history))

    async def note(request):
        body = await read_body(request)
        if set(body) != {"id", "text"}:
            raise ReceiptError("Choose a decision and supply one note.")
        return await run_bounded(request, lambda: _local(add_note, history, body["id"], body["text"]))

    async def export(request):
        response = await run_bounded(request, lambda: _local(export_records, history))
        if response.status == 200:
            response.headers["Content-Disposition"] = 'attachment; filename="decision-ledger.json"'
        return response

    app.router.add_get("/api/ledger", inventory)
    app.router.add_get("/api/ledger/export", export)
    app.router.add_post("/api/ledger/note", note)

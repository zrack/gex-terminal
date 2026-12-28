"""Workspace-owned preferences and a read-through index of sealed receipts."""

from __future__ import annotations

import os
from pathlib import Path
import secrets
import stat

from . import __version__
from .wind_tunnel_server import (
    BLIND_OPERATIONS, ID_PATTERN, ReceiptError, ReceiptStore, canonical_bytes, decode_json,
)

MODES = ("explore", "blind-study", "blind-review", "decision-brief",
         "level-watchlist", "watch-scorecard", "two-pass-scorecard")
OWNER = ".gex-workspace.json"
PREFERENCES = "preferences.json"
MARKER = {"schema": "gex-terminal.research-workspace.v1"}


def _preferences(mode, captures):
    if (mode not in MODES or not isinstance(captures, list) or len(captures) > 24
            or any(not isinstance(item, str) or not ID_PATTERN.fullmatch(item) for item in captures)
            or len(set(captures)) != len(captures)):
        raise ReceiptError("Invalid workspace selection.")
    return {"mode": mode, "captures": captures}


class History:
    """Use a distinct root so existing receipt directories retain their strict inventory."""

    def __init__(self, workspace: str | Path):
        self.path = Path(workspace).expanduser().absolute()
        self.fd = -1
        self.path.mkdir(parents=True, exist_ok=True, mode=0o700)
        if self.path.is_symlink():
            raise ReceiptError("Choose a private directory, not a link.")
        self.fd = os.open(self.path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            names = os.listdir(self.fd)
            if not names:
                self._write(OWNER, MARKER, create=True)
            if (names and OWNER not in names) or self._read(OWNER) != MARKER:
                raise ReceiptError("Choose an empty directory or a research workspace.")
        except BaseException:
            self.close()
            raise

    def _read(self, name, *, limit=4096):
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=self.fd)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ReceiptError("Invalid workspace file.")
            data = stream.read(limit + 1)
            if len(data) > limit:
                raise ReceiptError("Oversized workspace file.")
            return decode_json(data)

    def _write(self, name, value, *, create=False):
        pending = ".pending-" + secrets.token_hex(16)
        fd = os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=self.fd)
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(canonical_bytes(value))
                out.flush()
                os.fsync(out.fileno())
            if create:
                os.link(pending, name, src_dir_fd=self.fd, dst_dir_fd=self.fd)
            else:
                os.replace(pending, name, src_dir_fd=self.fd, dst_dir_fd=self.fd)
        finally:
            try:
                os.unlink(pending, dir_fd=self.fd)
            except FileNotFoundError:
                pass

    def store(self, mode):
        if mode not in MODES:
            raise ReceiptError("Unknown tool.")
        self.check_root()
        path = self.path / mode
        if path.is_symlink():
            raise ReceiptError("Linked tool directories are unsupported.")
        return path

    def check_root(self):
        if not os.path.samestat(os.fstat(self.fd), os.stat(self.path, follow_symlinks=False)):
            raise ReceiptError("Workspace moved. Restart the workspace.")

    def save(self, mode, ids):
        self._write(PREFERENCES, _preferences(mode, ids))

    def summary(self):
        try:
            settings = self._read(PREFERENCES)
        except FileNotFoundError:
            settings = {"mode": "explore", "captures": []}
        preferences = _preferences(settings.get("mode"), settings.get("captures"))
        rows, unavailable = [], []
        for mode in MODES:
            try:
                path = self.store(mode)
                if not path.exists():
                    continue
                store = ReceiptStore(path)
                try:
                    for item in store.list():
                        title = "Saved decision" if item["kind"] in BLIND_OPERATIONS else "Saved exploration"
                        rows.append({"id": item["id"], "title": title, "mode": mode,
                                     "kind": item["kind"], "created_at": item["created_at"]})
                finally:
                    store.close()
            except (ReceiptError, OSError):
                # Preserve the original files and let other tools remain usable.
                unavailable.append(mode)
        rows.sort(key=lambda item: (item["created_at"], item["id"]), reverse=True)
        return {"version": __version__, "preferences": preferences,
                "receipts": rows[:20], "unavailable": unavailable}

    def close(self):
        if self.fd != -1:
            os.close(self.fd)
            self.fd = -1

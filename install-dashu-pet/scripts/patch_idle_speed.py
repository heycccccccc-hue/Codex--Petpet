#!/usr/bin/env python3
"""Safely change Codex's built-in idle animation multiplier from 6x to 1x.

This is an optional macOS runtime patch. It is intentionally separate from
the Dashu pet installer because the multiplier affects every installed pet.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile


DEFAULT_ASAR = Path("/Applications/ChatGPT.app/Contents/Resources/app.asar")
SLOW_MARKER = b"I=6,L=[{rowIndex:0,columnIndex:0,frameDurationMs:280}"
FAST_MARKER = b"I=1,L=[{rowIndex:0,columnIndex:0,frameDurationMs:280}"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    slow_count = data.count(SLOW_MARKER)
    fast_count = data.count(FAST_MARKER)
    if slow_count == 1 and fast_count == 0:
        multiplier: int | None = 6
    elif slow_count == 0 and fast_count == 1:
        multiplier = 1
    else:
        multiplier = None
    return {
        "asar_path": str(path),
        "multiplier": multiplier,
        "slow_marker_count": slow_count,
        "fast_marker_count": fast_count,
        "sha256": sha256(path),
        "size": path.stat().st_size,
    }


def backup_path(root: Path, label: str) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    destination = root / f"{timestamp}-{label}" / "app.asar"
    suffix = 1
    while destination.exists():
        destination = root / f"{timestamp}-{label}-{suffix}" / "app.asar"
        suffix += 1
    destination.parent.mkdir(parents=True, exist_ok=False)
    return destination


def atomic_copy(source: Path, target: Path) -> None:
    with tempfile.NamedTemporaryFile(
        prefix=".app.asar-dashu-", dir=target.parent, delete=False
    ) as temporary:
        staged = Path(temporary.name)
    try:
        shutil.copy2(source, staged)
        with staged.open("rb") as handle:
            os.fsync(handle.fileno())
        os.replace(staged, target)
    except Exception:
        staged.unlink(missing_ok=True)
        raise


def apply_patch(asar: Path, backups: Path) -> dict[str, object]:
    before = inspect(asar)
    if before["multiplier"] == 1:
        return {"status": "already_patched", "verified": True, **before}
    if before["multiplier"] != 6:
        raise RuntimeError(
            "Unsupported Codex build: expected exactly one known 6x idle marker"
        )

    backup = backup_path(backups, "before-idle-1x")
    shutil.copy2(asar, backup)

    with tempfile.NamedTemporaryFile(
        prefix=".app.asar-idle-1x-", dir=asar.parent, delete=False
    ) as temporary:
        staged = Path(temporary.name)
    try:
        shutil.copy2(asar, staged)
        data = staged.read_bytes()
        offset = data.find(SLOW_MARKER)
        if offset < 0 or data.count(SLOW_MARKER) != 1:
            raise RuntimeError("Patch target changed while preparing the update")
        # The replacement has exactly the same length, so the ASAR header and
        # every file offset remain unchanged. Only the multiplier byte changes.
        with staged.open("r+b") as handle:
            handle.seek(offset + 2)
            handle.write(b"1")
            handle.flush()
            os.fsync(handle.fileno())
        staged_result = inspect(staged)
        if staged_result["multiplier"] != 1 or staged_result["size"] != before["size"]:
            raise RuntimeError("Staged patch failed verification")
        os.replace(staged, asar)
    except Exception:
        staged.unlink(missing_ok=True)
        raise

    after = inspect(asar)
    if after["multiplier"] != 1:
        atomic_copy(backup, asar)
        raise RuntimeError("Installed patch failed verification; original restored")
    return {
        "status": "patched",
        "verified": True,
        "backup_path": str(backup),
        "before_sha256": before["sha256"],
        **after,
    }


def restore(asar: Path, backup: Path, backups: Path) -> dict[str, object]:
    if not backup.is_file():
        raise RuntimeError(f"Backup does not exist: {backup}")
    backup_state = inspect(backup)
    if backup_state["multiplier"] != 6:
        raise RuntimeError("Selected backup is not a verified 6x Codex archive")
    rollback = backup_path(backups, "before-restore")
    shutil.copy2(asar, rollback)
    atomic_copy(backup, asar)
    result = inspect(asar)
    if result["multiplier"] != 6:
        atomic_copy(rollback, asar)
        raise RuntimeError("Restore failed verification; previous archive restored")
    return {
        "status": "restored",
        "verified": True,
        "rollback_backup_path": str(rollback),
        **result,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Patch Codex's macOS idle animation multiplier from 6x to 1x"
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--apply", action="store_true")
    action.add_argument("--verify", action="store_true")
    action.add_argument("--restore", metavar="BACKUP")
    parser.add_argument(
        "--asar",
        default=str(DEFAULT_ASAR),
        help=f"Codex app.asar path; defaults to {DEFAULT_ASAR}",
    )
    parser.add_argument(
        "--backup-root",
        default=str(Path.home() / ".codex" / "backups" / "chatgpt-app"),
    )
    args = parser.parse_args()

    asar = Path(args.asar).expanduser().resolve()
    backups = Path(args.backup_root).expanduser().resolve()
    if not asar.is_file():
        raise RuntimeError(f"Codex archive does not exist: {asar}")

    if args.verify:
        state = inspect(asar)
        state.update(status="verified" if state["multiplier"] in {1, 6} else "unsupported")
        state["verified"] = state["multiplier"] in {1, 6}
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0 if state["verified"] else 1
    if args.restore:
        result = restore(asar, Path(args.restore).expanduser().resolve(), backups)
    else:
        result = apply_patch(asar, backups)
    result["warning"] = (
        "This modifies a sealed application resource, affects every pet, may "
        "invalidate the app's code-signature assessment, and can be overwritten "
        "by a Codex update. Keep the reported backup."
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        raise SystemExit(1)

#!/usr/bin/env python3
"""Patch Codex pet timing to match working cadence and loop work continuously.

This is an optional macOS runtime patch. It is intentionally separate from
the Dashu pet installer because the player behavior affects every installed pet.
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
ORIGINAL_DURATIONS = (280, 110, 110, 140, 140, 320)
LEGACY_SMOOTH_DURATIONS = (167, 167, 167, 167, 167, 167)
MATCH_WORK_DURATIONS = (120, 120, 120, 120, 120, 220)


def idle_table(multiplier: int, durations: tuple[int, ...]) -> bytes:
    frames = b",".join(
        f"{{rowIndex:0,columnIndex:{index},frameDurationMs:{duration}}}".encode()
        for index, duration in enumerate(durations)
    )
    return f"I={multiplier},L=[".encode() + frames + b"]"


SLOW_TABLE = idle_table(6, ORIGINAL_DURATIONS)
FAST_UNEVEN_TABLE = idle_table(1, ORIGINAL_DURATIONS)
LEGACY_SMOOTH_TABLE = idle_table(1, LEGACY_SMOOTH_DURATIONS)
MATCH_WORK_TABLE = idle_table(1, MATCH_WORK_DURATIONS)

ORIGINAL_SEQUENCE = (
    b"function A(e,t){let n=z[e];if(t)return{frames:[n[0]],loopStartIndex:null};"
    b"if(e===`idle`)return{frames:R,loopStartIndex:0};let r=[...n,...n,...n];"
    b"return{frames:[...r,...R],loopStartIndex:r.length}}"
)
CONTINUOUS_RUNNING_CORE = (
    b"function A(e,t){let n=z[e];return{frames:t?[n[0]]:e==`idle`?R:"
    b"e[2]==`n`?n:[...n,...n,...n,...R],loopStartIndex:t?null:"
    b"e==`idle`||e[2]==`n`?0:3*n.length}}"
)
CONTINUOUS_RUNNING_SEQUENCE = CONTINUOUS_RUNNING_CORE + b" " * (
    len(ORIGINAL_SEQUENCE) - len(CONTINUOUS_RUNNING_CORE)
)

assert (
    len(SLOW_TABLE)
    == len(FAST_UNEVEN_TABLE)
    == len(LEGACY_SMOOTH_TABLE)
    == len(MATCH_WORK_TABLE)
)
assert len(ORIGINAL_SEQUENCE) == len(CONTINUOUS_RUNNING_SEQUENCE)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    table_counts = {
        "slow_6x": data.count(SLOW_TABLE),
        "uneven_1x": data.count(FAST_UNEVEN_TABLE),
        "legacy_smooth_1x": data.count(LEGACY_SMOOTH_TABLE),
        "match_work_1x": data.count(MATCH_WORK_TABLE),
    }
    matched_tables = [name for name, count in table_counts.items() if count == 1]
    idle_profile = matched_tables[0] if len(matched_tables) == 1 else None
    multiplier = 6 if idle_profile == "slow_6x" else 1 if idle_profile else None
    durations = (
        list(MATCH_WORK_DURATIONS)
        if idle_profile == "match_work_1x"
        else list(LEGACY_SMOOTH_DURATIONS)
        if idle_profile == "legacy_smooth_1x"
        else list(ORIGINAL_DURATIONS)
        if idle_profile in {"slow_6x", "uneven_1x"}
        else None
    )
    original_sequence_count = data.count(ORIGINAL_SEQUENCE)
    continuous_sequence_count = data.count(CONTINUOUS_RUNNING_SEQUENCE)
    if original_sequence_count == 1 and continuous_sequence_count == 0:
        running_continuous: bool | None = False
    elif original_sequence_count == 0 and continuous_sequence_count == 1:
        running_continuous = True
    else:
        running_continuous = None
    supported = idle_profile is not None and running_continuous is not None
    return {
        "asar_path": str(path),
        "supported": supported,
        "idle_profile": idle_profile,
        "multiplier": multiplier,
        "idle_frame_durations_ms": durations,
        "idle_matches_work": idle_profile == "match_work_1x",
        "running_continuous": running_continuous,
        "table_counts": table_counts,
        "original_sequence_count": original_sequence_count,
        "continuous_sequence_count": continuous_sequence_count,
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
    if before["idle_matches_work"] and before["running_continuous"]:
        return {"status": "already_patched", "verified": True, **before}
    if not before["supported"]:
        raise RuntimeError(
            "Unsupported Codex build: expected one known idle table and animation sequence"
        )

    backup = backup_path(backups, "before-match-work-idle-running-loop")
    shutil.copy2(asar, backup)

    with tempfile.NamedTemporaryFile(
        prefix=".app.asar-idle-1x-", dir=asar.parent, delete=False
    ) as temporary:
        staged = Path(temporary.name)
    try:
        shutil.copy2(asar, staged)
        data = staged.read_bytes()
        table_by_profile = {
            "slow_6x": SLOW_TABLE,
            "uneven_1x": FAST_UNEVEN_TABLE,
            "legacy_smooth_1x": LEGACY_SMOOTH_TABLE,
            "match_work_1x": MATCH_WORK_TABLE,
        }
        current_table = table_by_profile[str(before["idle_profile"])]
        if current_table != MATCH_WORK_TABLE:
            if data.count(current_table) != 1:
                raise RuntimeError("Idle timing target changed while preparing the update")
            data = data.replace(current_table, MATCH_WORK_TABLE, 1)
        if not before["running_continuous"]:
            if data.count(ORIGINAL_SEQUENCE) != 1:
                raise RuntimeError("Running sequence target changed while preparing the update")
            data = data.replace(ORIGINAL_SEQUENCE, CONTINUOUS_RUNNING_SEQUENCE, 1)
        # Both replacements are equal-length, preserving the ASAR header and offsets.
        with staged.open("wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        staged_result = inspect(staged)
        if (
            not staged_result["idle_matches_work"]
            or not staged_result["running_continuous"]
            or staged_result["size"] != before["size"]
        ):
            raise RuntimeError("Staged patch failed verification")
        os.replace(staged, asar)
    except Exception:
        staged.unlink(missing_ok=True)
        raise

    after = inspect(asar)
    if not after["idle_matches_work"] or not after["running_continuous"]:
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
    if not backup_state["supported"]:
        raise RuntimeError("Selected backup is not a recognized Codex archive")
    rollback = backup_path(backups, "before-restore")
    shutil.copy2(asar, rollback)
    atomic_copy(backup, asar)
    result = inspect(asar)
    if result["sha256"] != backup_state["sha256"]:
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
        description="Patch Codex so idle matches work timing and work loops continuously"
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
        fully_patched = bool(state["idle_matches_work"] and state["running_continuous"])
        state.update(
            status="verified" if fully_patched else "not_patched" if state["supported"] else "unsupported",
            verified=fully_patched,
        )
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0 if fully_patched else 1
    if args.restore:
        result = restore(asar, Path(args.restore).expanduser().resolve(), backups)
    else:
        result = apply_patch(asar, backups)
    result["warning"] = (
        "This modifies a sealed application resource, matches idle timing to work, "
        "keeps running animations active until state changes, affects every pet, may "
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

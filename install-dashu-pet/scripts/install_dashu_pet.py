#!/usr/bin/env python3
"""Install the exact Dashu pet bundle into a Codex home directory."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from datetime import datetime


PET_ID = "dashu"
EXPECTED_SHEET_SHA256 = "adce4996ee4c1762be886a2dfcd34d8000bd14225b6a46fd48a627988abca217"
REQUIRED_JSON = {
    "id": PET_ID,
    "displayName": "大鼠",
    "spritesheetPath": "spritesheet.webp",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_codex_home(argument: str | None) -> Path:
    if argument:
        return Path(argument).expanduser().resolve()
    configured = os.environ.get("CODEX_HOME")
    if configured:
        return Path(configured).expanduser().resolve()
    return (Path.home() / ".codex").resolve()


def validate_package(package_dir: Path) -> list[str]:
    errors: list[str] = []
    config_path = package_dir / "pet.json"
    sheet_path = package_dir / "spritesheet.webp"

    if not config_path.is_file():
        errors.append(f"missing {config_path}")
    else:
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"invalid pet.json: {exc}")
        else:
            for key, expected in REQUIRED_JSON.items():
                if config.get(key) != expected:
                    errors.append(
                        f"pet.json {key!r} is {config.get(key)!r}, expected {expected!r}"
                    )

    if not sheet_path.is_file():
        errors.append(f"missing {sheet_path}")
    elif sha256(sheet_path) != EXPECTED_SHEET_SHA256:
        errors.append("spritesheet.webp checksum does not match the approved Dashu release")

    return errors


def packages_match(source: Path, target: Path) -> bool:
    if validate_package(source) or validate_package(target):
        return False
    return sha256(source / "pet.json") == sha256(target / "pet.json")


def print_result(status: str, target: Path, backup: Path | None = None) -> None:
    result = {
        "status": status,
        "pet_id": PET_ID,
        "installed_path": str(target),
        "verified": status in {"installed", "already_installed", "verified"},
    }
    if backup is not None:
        result["backup_path"] = str(backup)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description="Install the bundled Dashu Codex pet")
    parser.add_argument(
        "--codex-home",
        help="Codex home used for installation; defaults to CODEX_HOME or ~/.codex",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Back up and replace a conflicting existing dashu package",
    )
    parser.add_argument(
        "--verify-installed",
        action="store_true",
        help="Verify the installed package without changing it",
    )
    args = parser.parse_args()

    skill_dir = Path(__file__).resolve().parent.parent
    source = skill_dir / "assets" / PET_ID
    codex_home = resolve_codex_home(args.codex_home)
    pets_dir = codex_home / "pets"
    target = pets_dir / PET_ID

    source_errors = validate_package(source)
    if source_errors:
        print(json.dumps({"status": "invalid_bundle", "errors": source_errors}, ensure_ascii=False, indent=2))
        return 1

    if args.verify_installed:
        errors = validate_package(target)
        if errors:
            print(json.dumps({"status": "verification_failed", "installed_path": str(target), "errors": errors}, ensure_ascii=False, indent=2))
            return 1
        if not packages_match(source, target):
            print(json.dumps({"status": "verification_failed", "installed_path": str(target), "errors": ["installed pet.json differs from the bundled release"]}, ensure_ascii=False, indent=2))
            return 1
        print_result("verified", target)
        return 0

    if target.exists() and packages_match(source, target):
        print_result("already_installed", target)
        return 0

    backup: Path | None = None
    if target.exists():
        if not args.force:
            print(
                json.dumps(
                    {
                        "status": "conflict",
                        "installed_path": str(target),
                        "message": "A different dashu package already exists; rerun with --force only after explicit user approval.",
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 2
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = pets_dir / f"{PET_ID}.backup-{timestamp}"
        suffix = 1
        while backup.exists():
            backup = pets_dir / f"{PET_ID}.backup-{timestamp}-{suffix}"
            suffix += 1
        target.rename(backup)

    pets_dir.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{PET_ID}-install-", dir=pets_dir))
    try:
        shutil.copy2(source / "pet.json", staging / "pet.json")
        shutil.copy2(source / "spritesheet.webp", staging / "spritesheet.webp")
        installed_errors = validate_package(staging)
        if installed_errors:
            raise RuntimeError("; ".join(installed_errors))
        staging.rename(target)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        if backup is not None and not target.exists():
            backup.rename(target)
        raise

    if not packages_match(source, target):
        raise RuntimeError("post-install verification failed")

    print_result("installed", target, backup)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        raise SystemExit(1)

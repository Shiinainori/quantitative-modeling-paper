#!/usr/bin/env python3
"""Write a portable SHA-256 manifest for a skill directory."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


EXCLUDED_DIRS = {"__pycache__", ".git"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}
EXCLUDED_NAMES = {"MANIFEST.sha256"}


def build_manifest(root: Path) -> list[str]:
    root = root.resolve()
    entries: list[tuple[str, str]] = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if not path.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in relative.parts):
            continue
        if path.suffix.lower() in EXCLUDED_SUFFIXES or path.name in EXCLUDED_NAMES:
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        entries.append((relative.as_posix(), digest))
    entries.sort(key=lambda item: item[0])
    return [f"{digest}  {relative}" for relative, digest in entries]


def write_manifest(root: Path, output: Path) -> int:
    rows = build_manifest(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    return len(rows)


def verify_manifest(root: Path, output: Path) -> list[str]:
    if not output.is_file():
        return [f"manifest missing: {output.name}"]
    expected = build_manifest(root)
    actual = output.read_text(encoding="utf-8").splitlines()
    if expected == actual:
        return []
    expected_set = set(expected)
    actual_set = set(actual)
    errors = [f"missing or changed: {row.rsplit('  ', 1)[1]}" for row in sorted(expected_set - actual_set)]
    errors += [f"unexpected or stale: {row.rsplit('  ', 1)[1]}" for row in sorted(actual_set - expected_set)]
    if not errors:
        errors.append("manifest ordering differs")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    output = (args.output or root / "MANIFEST.sha256").resolve()
    if args.check:
        errors = verify_manifest(root, output)
        if errors:
            print("manifest: FAIL")
            for error in errors:
                print(f"  {error}")
            return 1
        print("manifest: PASS")
        return 0
    count = write_manifest(root, output)
    print(f"manifest: {count} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

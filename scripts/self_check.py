#!/usr/bin/env python3
"""Audit skill structure, portability, script completeness, and CLI health."""

from __future__ import annotations

import argparse
import ast
import importlib.util
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from common import read_text, utc_now, write_json_atomic


_LEGACY_TOKEN_HEX = (
    "4d4f444558",
    "4d485f",
    "434c415544452e6d64",
    "2e6d682f",
    "453a5c6d68",
)
LEGACY_TOKENS = tuple(bytes.fromhex(value).decode("ascii") for value in _LEGACY_TOKEN_HEX)
PLACEHOLDER_RE = re.compile(r"\b(?:TODO|TBD|FIXME)\b")
VERSION_SUFFIX_RE = re.compile(r"-v\d+(?:[.-][0-9a-z]+)*$", re.IGNORECASE)


def skill_names_compatible(directory_name: str, frontmatter_name: str) -> bool:
    """Allow a repository checkout label to differ only by a version suffix."""
    if not directory_name or not frontmatter_name:
        return False
    if directory_name == frontmatter_name:
        return True
    if not VERSION_SUFFIX_RE.search(directory_name) or not VERSION_SUFFIX_RE.search(frontmatter_name):
        return False
    return VERSION_SUFFIX_RE.sub("", directory_name) == VERSION_SUFFIX_RE.sub("", frontmatter_name)


def _frontmatter(text: str) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, ["SKILL.md must start with YAML frontmatter"]
    try:
        end = next(index for index in range(1, len(lines)) if lines[index].strip() == "---")
    except StopIteration:
        return {}, ["SKILL.md frontmatter is not closed"]
    fields: dict[str, str] = {}
    for line in lines[1:end]:
        if ":" not in line or line.startswith((" ", "\t")):
            continue
        name, value = line.split(":", 1)
        fields[name.strip()] = value.strip()
    for required in ("name", "description"):
        if not fields.get(required):
            errors.append(f"frontmatter missing {required}")
    return fields, errors


def _python_compile(scripts: list[Path]) -> list[str]:
    errors = []
    for path in scripts:
        result = subprocess.run(
            [sys.executable, "-m", "py_compile", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode != 0:
            errors.append(f"compile failed: {path.name}: {result.stderr.strip()}")
    return errors


def _local_imports(scripts: list[Path]) -> list[str]:
    errors: list[str] = []
    local_names = {path.stem for path in scripts}
    scripts_dir = str(scripts[0].parent) if scripts else ""
    if scripts_dir and scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    for path in scripts:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            errors.append(f"parse failed: {path.name}: {exc}")
            continue
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module.split(".")[0]]
            for name in names:
                if name in local_names:
                    continue
                if importlib.util.find_spec(name) is None:
                    errors.append(f"{path.name}: unresolved import {name}")
    return errors


def _cli_help(scripts: list[Path]) -> list[str]:
    errors = []
    for path in scripts:
        if path.name in {"common.py", "self_check.py"}:
            continue
        result = subprocess.run(
            [sys.executable, str(path), "--help"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        if result.returncode != 0:
            errors.append(f"{path.name} --help failed: {result.stderr.strip()[:300]}")
    return errors


def audit(root: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    errors: list[str] = []
    warnings: list[str] = []

    skill_path = root / "SKILL.md"
    skill_text = read_text(skill_path)
    fields, frontmatter_errors = _frontmatter(skill_text)
    errors.extend(frontmatter_errors)
    checks.append({"name": "frontmatter", "passed": not frontmatter_errors, "detail": fields})
    frontmatter_name = fields.get("name", "")
    name_ok = skill_names_compatible(root.name, frontmatter_name)
    checks.append(
        {
            "name": "skill directory matches frontmatter skill family",
            "passed": name_ok,
            "detail": f"{root.name} / {frontmatter_name}",
        }
    )
    if not name_ok:
        errors.append("skill directory name differs from frontmatter skill family")

    line_count = len(skill_text.splitlines())
    checks.append(
        {
            "name": "SKILL.md stays within progressive-disclosure budget",
            "passed": line_count <= 500,
            "detail": f"{line_count} lines",
        }
    )
    if line_count > 500:
        errors.append("SKILL.md exceeds 500 lines")

    text_files = [
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in {".md", ".py", ".json", ".txt", ".yaml", ".yml"}
    ]
    legacy_hits: list[str] = []
    placeholders: list[str] = []
    for path in text_files:
        text = read_text(path)
        relative = path.relative_to(root).as_posix()
        for token in LEGACY_TOKENS:
            if token.lower() in text.lower():
                legacy_hits.append(f"{relative}: {token}")
        if path.suffix.lower() == ".md":
            for match in PLACEHOLDER_RE.finditer(text):
                placeholders.append(f"{relative}: {match.group(0)}")
    checks.append({"name": "no legacy runtime bindings", "passed": not legacy_hits, "detail": legacy_hits[:20]})
    checks.append({"name": "no unresolved placeholders", "passed": not placeholders, "detail": placeholders[:20]})
    if legacy_hits:
        errors.append(f"legacy runtime bindings found: {legacy_hits[:10]}")
    if placeholders:
        errors.append(f"unresolved placeholders found: {placeholders[:10]}")

    referenced_scripts = set(re.findall(r"scripts/([A-Za-z0-9_.-]+\.py)", "\n".join(read_text(path) for path in text_files)))
    missing_scripts = [name for name in sorted(referenced_scripts) if not (root / "scripts" / name).is_file()]
    checks.append(
        {
            "name": "all documented scripts exist",
            "passed": not missing_scripts,
            "detail": missing_scripts,
        }
    )
    if missing_scripts:
        errors.append(f"documented scripts missing: {missing_scripts}")

    referenced_refs = set(re.findall(r"references/([A-Za-z0-9_.-]+\.md)", skill_text))
    missing_refs = [name for name in sorted(referenced_refs) if not (root / "references" / name).is_file()]
    checks.append(
        {
            "name": "all documented references exist",
            "passed": not missing_refs,
            "detail": missing_refs,
        }
    )
    if missing_refs:
        errors.append(f"documented references missing: {missing_refs}")

    scripts = sorted((root / "scripts").glob("*.py"))
    checks.append({"name": "bundled scripts found", "passed": bool(scripts), "detail": len(scripts)})
    compile_errors = _python_compile(scripts)
    errors.extend(compile_errors)
    checks.append({"name": "all scripts compile", "passed": not compile_errors, "detail": compile_errors})

    import_errors = _local_imports(scripts)
    errors.extend(import_errors)
    checks.append({"name": "all imports resolve", "passed": not import_errors, "detail": import_errors})

    help_errors = _cli_help(scripts)
    errors.extend(help_errors)
    checks.append({"name": "CLI tools respond to --help", "passed": not help_errors, "detail": help_errors})

    empty_files = [
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and path.stat().st_size == 0
    ]
    checks.append({"name": "no empty bundled files", "passed": not empty_files, "detail": empty_files})
    if empty_files:
        warnings.append(f"empty files: {empty_files}")

    result = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "skill_root": ".",
        "skill_root_name": root.name,
        "skill_name": fields.get("name"),
        "passed": not errors,
        "summary": {
            "checks": len(checks),
            "passed": sum(1 for item in checks if item["passed"]),
            "failed": sum(1 for item in checks if not item["passed"]),
            "errors": len(errors),
            "warnings": len(warnings),
        },
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    result = audit(root)
    report_path = (args.report or root / "SKILL_SELF_CHECK.json").resolve()
    write_json_atomic(report_path, result)
    print(
        f"self_check: {'PASS' if result['passed'] else 'FAIL'} "
        f"({result['summary']['passed']}/{result['summary']['checks']} checks)"
    )
    for error in result["errors"]:
        print(f"  FAIL: {error}")
    for warning in result["warnings"]:
        print(f"  WARN: {warning}")
    try:
        displayed_report = report_path.relative_to(Path.cwd())
    except ValueError:
        displayed_report = Path(report_path.name)
    print(f"  report: {displayed_report}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

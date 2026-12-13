#!/usr/bin/env python3
"""Check the structural completeness and freshness of a modeling workspace."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any, Callable

from common import load_json, read_text, utc_now, write_json_atomic
from figure_style import audit_root as audit_figure_style


PLACEHOLDER_RE = re.compile(r"\b(?:TODO|TBD|FIXME)\b|\[(?:VERIFY|待核实|需补充文献)\]", re.IGNORECASE)


def _exists(path: Path) -> tuple[bool, str]:
    return (path.exists(), str(path))


def _nonempty_file(path: Path) -> tuple[bool, str]:
    return (path.is_file() and path.stat().st_size > 0, str(path))


def _json_object(path: Path) -> tuple[bool, str]:
    value = load_json(path)
    return (isinstance(value, dict), str(path))


def _heading_present(text: str, names: list[str]) -> bool:
    for line in text.splitlines():
        if not line.lstrip().startswith("#"):
            continue
        lowered = line.lower()
        if any(name.lower() in lowered for name in names):
            return True
    return False


def _check_intake(root: Path) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    state_path = root / "PROJECT_STATE.json"
    state_ok, _ = _json_object(state_path)
    checks.append({"name": "project state exists", "passed": state_ok, "path": str(state_path)})

    source_path = root / "inputs" / "SOURCES.json"
    source_data = load_json(source_path)
    valid_sources = isinstance(source_data, dict) and isinstance(source_data.get("sources"), list)
    checks.append({"name": "source inventory is valid", "passed": valid_sources, "path": str(source_path)})
    if valid_sources:
        count = len(source_data.get("sources", []))
        checks.append(
            {
                "name": "source inventory populated",
                "passed": count > 0 or bool(str(source_data.get("notes", "")).strip()),
                "detail": f"{count} source records",
            }
        )
    requirements_path = root / "analysis" / "COMPETITION_REQUIREMENTS.json"
    requirements = load_json(requirements_path)
    requirements_ok = isinstance(requirements, dict) and isinstance(requirements.get("requirements"), list)
    checks.append(
        {"name": "competition requirements are structured", "passed": requirements_ok, "path": str(requirements_path)}
    )
    if requirements_ok:
        rows = requirements.get("requirements", [])
        classified = all(isinstance(item, dict) and item.get("source_class") for item in rows)
        checks.append(
            {
                "name": "requirements preserve source provenance",
                "passed": classified,
                "detail": f"{sum(1 for item in rows if isinstance(item, dict) and item.get('source_class'))}/{len(rows)} classified",
            }
        )
    problem_type_path = root / "analysis" / "PROBLEM_TYPE.json"
    problem_type = load_json(problem_type_path)
    type_ok = isinstance(problem_type, dict) and bool(problem_type.get("primary_type"))
    checks.append({"name": "problem type is classified", "passed": type_ok, "path": str(problem_type_path)})
    plan_path = root / "PAPER_STRUCTURE_PLAN.md"
    plan_ok, _ = _nonempty_file(plan_path)
    checks.append({"name": "paper structure plan exists", "passed": plan_ok, "path": str(plan_path)})
    return checks


def _check_analysis(root: Path) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    analysis_path = root / "analysis" / "PROBLEM_ANALYSIS.md"
    ok, _ = _nonempty_file(analysis_path)
    checks.append({"name": "problem analysis exists", "passed": ok, "path": str(analysis_path)})
    if ok:
        text = read_text(analysis_path)
        required_groups = {
            "problem understanding": ["problem understanding", "问题理解", "problem restatement"],
            "subproblems": ["subproblems", "questions", "子问题", "问题拆解"],
            "assumptions": ["assumptions", "假设"],
            "validation": ["validation", "验证", "检验"],
            "capability": ["capability", "能力"],
        }
        for label, names in required_groups.items():
            checks.append(
                {
                    "name": f"analysis section: {label}",
                    "passed": _heading_present(text, names),
                    "path": str(analysis_path),
                }
            )

    facts_path = root / "analysis" / "PROBLEM_FACTS.json"
    facts = load_json(facts_path)
    facts_ok = isinstance(facts, dict) and isinstance(facts.get("facts", facts.get("items")), list)
    checks.append({"name": "problem facts are structured", "passed": facts_ok, "path": str(facts_path)})

    capability_path = root / "analysis" / "CAPABILITY_CHECKLIST.json"
    capability = load_json(capability_path)
    capability_ok = isinstance(capability, dict) and isinstance(capability.get("capabilities"), list)
    checks.append(
        {
            "name": "capability checklist is structured",
            "passed": capability_ok,
            "path": str(capability_path),
        }
    )
    if capability_ok:
        valid_items = []
        for item in capability.get("capabilities", []):
            valid_items.append(
                isinstance(item, dict)
                and bool(item.get("id"))
                and bool(item.get("name"))
                and bool(item.get("falsifiable_check"))
            )
        checks.append(
            {
                "name": "capability items have falsifiable checks",
                "passed": bool(valid_items) and all(valid_items),
                "detail": f"{sum(valid_items)}/{len(valid_items)} valid",
            }
        )
    return checks


def _check_modeling(root: Path) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    report_path = root / "model" / "MODELING_REPORT.md"
    ok, _ = _nonempty_file(report_path)
    checks.append({"name": "modeling report exists", "passed": ok, "path": str(report_path)})
    if ok:
        text = read_text(report_path)
        groups = {
            "assumptions": ["assumptions", "假设"],
            "notation": ["notation", "symbols", "符号"],
            "model": ["model", "模型"],
            "validation": ["validation", "验证", "检验"],
            "limitations": ["limitations", "局限", "限制"],
        }
        for label, names in groups.items():
            checks.append(
                {
                    "name": f"modeling section: {label}",
                    "passed": _heading_present(text, names),
                    "path": str(report_path),
                }
            )

    contract_path = root / "model" / "MODEL_CONTRACT.json"
    contract = load_json(contract_path)
    contract_ok = isinstance(contract, dict) and isinstance(contract.get("questions"), list)
    checks.append({"name": "model contract is structured", "passed": contract_ok, "path": str(contract_path)})
    if contract_ok:
        questions = contract.get("questions", [])
        checks.append(
            {
                "name": "model contract covers at least one question",
                "passed": bool(questions),
                "detail": f"{len(questions)} questions",
            }
        )
    return checks


def _check_implementation(root: Path) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    code_dir = root / "code"
    code_files = list(code_dir.rglob("*.py")) if code_dir.exists() else []
    checks.append(
        {
            "name": "implementation contains Python code",
            "passed": bool(code_files),
            "detail": f"{len(code_files)} Python files",
        }
    )
    readme = code_dir / "README.md"
    checks.append({"name": "code README exists", "passed": readme.is_file(), "path": str(readme)})

    results_json = root / "RESULTS.json"
    results_data = load_json(results_json)
    results_ok = isinstance(results_data, dict) and isinstance(results_data.get("questions"), dict)
    checks.append({"name": "machine-readable results exist", "passed": results_ok, "path": str(results_json)})

    results_md = root / "RESULTS.md"
    checks.append({"name": "human results summary exists", "passed": results_md.is_file(), "path": str(results_md)})

    audit_path = root / "audit" / "CAPABILITY_AUDIT.json"
    audit_data = load_json(audit_path)
    if isinstance(audit_data, dict):
        audit_rows = audit_data.get("capabilities", audit_data.get("results", []))
    elif isinstance(audit_data, list):
        audit_rows = audit_data
    else:
        audit_rows = []
    audit_ok = isinstance(audit_rows, list) and bool(audit_rows)
    checks.append({"name": "capability audit exists", "passed": audit_ok, "path": str(audit_path)})
    if audit_ok:
        blocked = [
            row
            for row in audit_rows
            if isinstance(row, dict) and row.get("status") not in {"pass", "not_applicable"}
        ]
        checks.append(
            {
                "name": "required capabilities are not failed or pending",
                "passed": not blocked,
                "detail": f"{len(blocked)} blocked capabilities",
            }
        )
    return checks


def _check_figures(root: Path, allow_no_figures: bool) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    manifest_path = root / "figures" / "FIGURES.json"
    manifest = load_json(manifest_path)
    figures = manifest.get("figures", []) if isinstance(manifest, dict) else []
    if allow_no_figures and isinstance(manifest, dict) and not figures:
        checks.append({"name": "figure manifest allows zero figures", "passed": True, "path": str(manifest_path)})
    else:
        checks.append(
            {
                "name": "figure manifest contains figures",
                "passed": isinstance(figures, list) and bool(figures),
                "path": str(manifest_path),
            }
        )

    if isinstance(figures, list):
        missing: list[str] = []
        missing_sources: list[str] = []
        for item in figures:
            if not isinstance(item, dict):
                missing.append("<invalid figure record>")
                continue
            file_value = str(item.get("file", ""))
            source_value = str(item.get("source", ""))
            if not file_value or not (root / file_value).is_file():
                missing.append(file_value or "<missing file>")
            if source_value and not (root / source_value).is_file():
                missing_sources.append(source_value)
        checks.append(
            {
                "name": "all declared figure files exist",
                "passed": not missing,
                "detail": f"missing: {missing[:8]}" if missing else f"{len(figures)} files",
            }
        )
        checks.append(
            {
                "name": "all declared figure sources exist",
                "passed": not missing_sources,
                "detail": f"missing: {missing_sources[:8]}" if missing_sources else "ok",
            }
        )

    report_path = root / "figures" / "FIGURE_REPORT.md"
    checks.append({"name": "figure report exists", "passed": report_path.is_file(), "path": str(report_path)})
    style_path = root / "figures" / "STYLE.json"
    checks.append({"name": "competition figure style exists", "passed": style_path.is_file(), "path": str(style_path)})
    style_audit = audit_figure_style(root, strict=True)
    checks.append(
        {
            "name": "competition figure style audit passed",
            "passed": bool(style_audit.get("passed")),
            "path": str(root / "figures" / "STYLE_AUDIT.json"),
            "detail": style_audit.get("problems", [])[:10],
        }
    )
    return checks


def _fresh(path: Path, dependencies: list[Path]) -> bool:
    if not path.is_file():
        return False
    existing = [dependency for dependency in dependencies if dependency.is_file()]
    if not existing:
        return True
    return path.stat().st_mtime >= max(item.stat().st_mtime for item in existing)


def _check_writing(root: Path, allow_no_literature: bool) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    paper_dir = root / "paper"
    main_tex = paper_dir / "main.tex"
    checks.append({"name": "manuscript main source exists", "passed": main_tex.is_file(), "path": str(main_tex)})
    sections = list((paper_dir / "sections").glob("*.tex"))
    checks.append(
        {
            "name": "manuscript has section sources",
            "passed": bool(sections),
            "detail": f"{len(sections)} section files",
        }
    )

    paper_text = "\n".join(read_text(path) for path in [main_tex, *sections] if path.is_file())
    placeholders = sorted(set(match.group(0) for match in PLACEHOLDER_RE.finditer(paper_text)))
    checks.append(
        {
            "name": "manuscript contains no unresolved placeholders",
            "passed": not placeholders,
            "detail": placeholders,
        }
    )

    has_citation = bool(re.search(r"\\[A-Za-z]*cite[A-Za-z]*\*?(?:\s*\[[^\]]*\])*\s*\{", paper_text))
    bib_path = paper_dir / "references.bib"
    audit_path = root / "references" / "LITERATURE_AUDIT.json"
    audit = load_json(audit_path)
    literature_ok = isinstance(audit, dict) and audit.get("passed") is True
    references_required = has_citation and not allow_no_literature
    checks.append(
        {
            "name": "referenced paper has BibTeX source",
            "passed": (bib_path.is_file() or not references_required),
            "path": str(bib_path),
        }
    )
    checks.append(
        {
            "name": "strict literature audit passed",
            "passed": literature_ok or not references_required,
            "path": str(audit_path),
        }
    )
    if references_required and literature_ok:
        mode = audit.get("mode", {}) if isinstance(audit.get("mode"), dict) else {}
        checks.append(
            {
                "name": "literature audit used strict mode",
                "passed": mode.get("strict") is True and mode.get("online") == "required",
                "detail": mode,
            }
        )
    return checks


def _check_compile(root: Path, allow_no_literature: bool) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    pdf_path = root / "paper" / "main.pdf"
    pdf_ok = pdf_path.is_file() and pdf_path.stat().st_size > 8
    if pdf_ok:
        with pdf_path.open("rb") as stream:
            pdf_ok = stream.read(5) == b"%PDF-"
    checks.append({"name": "final PDF exists and has PDF signature", "passed": pdf_ok, "path": str(pdf_path)})

    report_path = root / "paper" / "COMPILE_REPORT.md"
    checks.append({"name": "compile report exists", "passed": report_path.is_file(), "path": str(report_path)})

    dependencies = [
        root / "paper" / "main.tex",
        *list((root / "paper" / "sections").glob("*.tex")),
        root / "paper" / "references.bib",
    ]
    manifest = load_json(root / "figures" / "FIGURES.json", {})
    if isinstance(manifest, dict):
        for item in manifest.get("figures", []):
            if isinstance(item, dict) and item.get("file"):
                dependencies.append(root / str(item["file"]))
    checks.append(
        {
            "name": "final PDF is newer than active sources",
            "passed": _fresh(pdf_path, dependencies),
            "path": str(pdf_path),
        }
    )

    audit_path = root / "references" / "LITERATURE_AUDIT.json"
    audit = load_json(audit_path)
    literature_ok = isinstance(audit, dict) and audit.get("passed") is True
    checks.append(
        {
            "name": "final literature audit passed",
            "passed": literature_ok or allow_no_literature,
            "path": str(audit_path),
        }
    )
    if literature_ok:
        ledger = root / "references" / "literature.jsonl"
        bib = root / "paper" / "references.bib"
        checks.append(
            {
                "name": "literature audit is newer than ledger and BibTeX",
                "passed": _fresh(audit_path, [ledger, bib]),
                "path": str(audit_path),
            }
        )
    return checks


CHECKS: dict[str, Callable[[], list[dict[str, Any]]]] = {}


def run_stage(
    root: Path,
    stage: str,
    *,
    allow_no_figures: bool = False,
    allow_no_literature: bool = False,
) -> list[dict[str, Any]]:
    if stage == "intake":
        return _check_intake(root)
    if stage == "analysis":
        return _check_analysis(root)
    if stage == "modeling":
        return _check_modeling(root)
    if stage == "implementation":
        return _check_implementation(root)
    if stage == "figures":
        return _check_figures(root, allow_no_figures)
    if stage == "writing":
        return _check_writing(root, allow_no_literature)
    if stage == "compile":
        return _check_compile(root, allow_no_literature)
    raise ValueError(f"unknown stage: {stage}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument(
        "--stage",
        required=True,
        choices=["intake", "analysis", "modeling", "implementation", "figures", "writing", "compile", "all"],
    )
    parser.add_argument("--allow-no-figures", action="store_true")
    parser.add_argument("--allow-no-literature", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()

    stages = (
        ["intake", "analysis", "modeling", "implementation", "figures", "writing", "compile"]
        if args.stage == "all"
        else [args.stage]
    )
    all_checks: list[dict[str, Any]] = []
    for stage in stages:
        for check in run_stage(
            root,
            stage,
            allow_no_figures=args.allow_no_figures,
            allow_no_literature=args.allow_no_literature,
        ):
            check["stage"] = stage
            all_checks.append(check)

    failed = [check for check in all_checks if not check.get("passed")]
    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "root": str(root),
        "stage": args.stage,
        "passed": not failed,
        "summary": {
            "checks": len(all_checks),
            "passed": len(all_checks) - len(failed),
            "failed": len(failed),
        },
        "checks": all_checks,
    }
    report_path = root / "audit" / "WORKFLOW_CHECK.json"
    write_json_atomic(report_path, report)
    print(
        f"workflow_check[{args.stage}]: {'PASS' if report['passed'] else 'FAIL'} "
        f"({report['summary']['passed']}/{report['summary']['checks']} checks)"
    )
    for check in failed:
        print(f"  FAIL [{check['stage']}] {check['name']}: {check.get('path') or check.get('detail') or ''}")
    print(f"  report: {report_path}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Check the structural completeness and freshness of a modeling workspace."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Callable

from common import load_json, read_text, sha256_file, utc_now, write_json_atomic
from diagram_kit import validate_manifest_diagrams
from figure_style import audit_root as audit_figure_style
from gate_check import (
    GATES,
    claim_trace_checks,
    gate_profile,
    gate_verdict_checks,
    ledger_checks,
    preflight_checks,
    repair_resolution_checks,
)


PLACEHOLDER_RE = re.compile(r"\b(?:TODO|TBD|FIXME)\b|\[(?:VERIFY|待核实|需补充文献)\]", re.IGNORECASE)
CITATION_RE = re.compile(r"\\[A-Za-z]*cite[A-Za-z]*\*?(?:\s*\[[^\]]*\])*\s*\{")
EMPHASIS_RE = re.compile(r"\\(?:textbf|bfseries|mathbf|bm)\s*(?:\{[^{}]{1,300}\}|(?=[\s}\\]))")
ABSTRACT_NUMBER_EMPHASIS_RE = re.compile(r"\\textbf\s*\{[^{}]*\d")
ABSTRACT_FORMULA_EMPHASIS_RE = re.compile(r"\\(?:mathbf|bm)\s*\{")
EMPHASIS_PROHIBITION_RE = re.compile(
    r"(?:摘要|全文|正文|论文|emphasis|bold)[^。；.\n]{0,80}"
    r"(?:不得|禁止|不能|不允许|不要|prohibited|forbidden|not permitted)[^。；.\n]{0,50}"
    r"(?:加粗|粗体|强调|bold|emphasis)",
    re.IGNORECASE,
)
EMPHASIS_ROLE_PATTERNS = (
    ("evaluation", re.compile(r"evaluat|limitation|generaliz|conclusion|评价|局限|推广|结论", re.I)),
    ("validation", re.compile(r"validat|sensitiv|robust|audit|检验|验证|敏感|稳健|审计", re.I)),
    ("assumptions", re.compile(r"assumption|simplification|假设", re.I)),
    ("model", re.compile(r"model|equation|constraint|formulation|模型|方程|公式|约束", re.I)),
    ("results", re.compile(r"result|solution|analysis|mechanism|question|结果|求解|分析|机制|问题|\bq[1-9]\b", re.I)),
)
SECTION_HEADING_RE = re.compile(r"\\(?:section|chapter)\*?\s*\{([^{}]+)\}")
FORCED_BREAK_RE = re.compile(r"\\(?:clearpage|newpage|pagebreak)\b")
TOC_RE = re.compile(r"\\tableofcontents\b")
TEX_HEADING_RE = re.compile(r"\\(section|subsection)\*?\s*\{([^{}]*)\}")
INPUT_RE = re.compile(r"\\(?:input|include)\s*\{\s*([^{}]+?)\s*\}")
RESTATEMENT_HEADING_RE = re.compile(
    r"问题\s*重\s*述|问题\s*提\s*出|Problem\s+(?:Restatement|Statement)", re.I
)
ASSUMPTION_HEADING_RE = re.compile(r"模型\s*假\s*设|^假\s*设|Assumptions?", re.I)
VALIDATION_HEADING_RE = re.compile(
    r"模型\s*检\s*验|模型\s*验\s*证|模型\s*评\s*价|Validation|Model\s+(?:Checking|Validation)", re.I
)
GENERALIZATION_HEADING_RE = re.compile(r"模型\s*推\s*广|^推\s*广|Generalization", re.I)
QUESTION_HEADING_RE = re.compile(r"问题\s*[一二三四五六七八九十0-9]|Question\s*\d", re.I)
MODEL_HEADING_RE = re.compile(r"模型|Model", re.I)
REFERENCE_HEADING_RE = re.compile(r"参考文献|References|附录|Appendix", re.I)
BODY_BOLD_RE = re.compile(r"\\(?:textbf|bfseries|bf)\b|\{\\bf\b")
DISPLAY_MATH_RE = re.compile(r"\\begin\{(?:equation|align|gather|multline|eqnarray)\*?\}")
ABSTRACT_BLOCK_RE = re.compile(r"\\begin\s*\{abstract\}.*?\\end\s*\{abstract\}", re.S)
WORKLOG_ID_RE = re.compile(r"^MW-[A-Za-z0-9][A-Za-z0-9._-]*$")
WORKLOG_FIELD_RE = re.compile(
    r"^\s*[-*]?\s*(equation|discretization|code|intermediate|check|status|revision)\s*[:：]\s*(.*)$",
    re.I | re.M,
)
WORKLOG_STATUSES = {"verified", "suspect", "refuted", "fixed", "pending"}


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
    if gate_profile(root) == "integrated":
        checks.extend(preflight_checks(root))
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


def _expand_tex(root: Path, text: str, depth: int = 0) -> str:
    if depth > 3:
        return text

    def replace(match: re.Match[str]) -> str:
        relative = match.group(1).strip()
        candidate = root / "paper" / relative
        if not candidate.suffix:
            candidate = candidate.with_suffix(".tex")
        if candidate.is_file():
            return _expand_tex(root, read_text(candidate), depth + 1)
        return match.group(0)

    return INPUT_RE.sub(replace, text)


def _tex_headings(text: str) -> list[dict[str, Any]]:
    matches = list(TEX_HEADING_RE.finditer(text))
    headings: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        headings.append(
            {
                "level": match.group(1),
                "title": match.group(2).strip(),
                "start": match.start(),
                "body": text[match.end() : end],
            }
        )
    return headings


def _top_level_blocks(text: str, headings: list[dict[str, Any]]) -> list[tuple[dict[str, Any], str]]:
    tops = [item for item in headings if item["level"] == "section"]
    blocks: list[tuple[dict[str, Any], str]] = []
    for index, item in enumerate(tops):
        end = tops[index + 1]["start"] if index + 1 < len(tops) else len(text)
        blocks.append((item, text[item["start"] : end]))
    return blocks


def _visible_chars(text: str) -> int:
    stripped = re.sub(r"(?<!\\)%.*$", "", text, flags=re.M)
    stripped = re.sub(r"\\[A-Za-z]+\*?", "", stripped)
    stripped = re.sub(r"[{}$&~^_\\\s]", "", stripped)
    return len(stripped)


def _math_worklog_checks(root: Path) -> list[dict[str, Any]]:
    path = root / "work" / "MATH_WORKLOG.md"
    if not path.is_file():
        return [
            {
                "name": "math worklog exists for long-context recovery",
                "passed": False,
                "path": str(path),
                "detail": "Create work/MATH_WORKLOG.md; it is agent-facing and append-only.",
            }
        ]
    text = read_text(path)
    entries = [block for block in re.split(r"^##\s+", text, flags=re.M)[1:] if block.strip()]
    checks: list[dict[str, Any]] = []
    problems: list[str] = []
    verified = 0
    for index, block in enumerate(entries):
        lines = block.strip().splitlines()
        entry_id = lines[0].split("|")[0].strip()
        if not WORKLOG_ID_RE.match(entry_id):
            problems.append(f"entry {index + 1}: heading must start with an MW-... id")
            continue
        fields: dict[str, str] = {}
        for name, value in WORKLOG_FIELD_RE.findall(block):
            fields[name.lower()] = value.strip()
        for required in ("equation", "code", "check", "status"):
            if not fields.get(required):
                problems.append(f"{entry_id}: missing `{required}` field")
        status = fields.get("status", "").lower()
        if status and status not in WORKLOG_STATUSES:
            problems.append(f"{entry_id}: status must be one of {sorted(WORKLOG_STATUSES)}")
        if status == "verified":
            verified += 1
        if status in {"suspect", "refuted"} and not fields.get("revision"):
            problems.append(f"{entry_id}: suspect/refuted entry needs a `revision` line")
        code_value = fields.get("code", "")
        if code_value and code_value.lower() not in {"n/a", "na", "not_applicable"}:
            code_match = re.match(r"^(.+?):(\d+)(?:-\d+)?$", code_value)
            if not code_match:
                problems.append(f"{entry_id}: code must look like `path/file.py:line`")
            elif not (root / code_match.group(1).strip()).is_file():
                problems.append(f"{entry_id}: code path does not exist: {code_match.group(1).strip()}")
    checks.append(
        {
            "name": "math worklog records derival steps with code anchors",
            "passed": bool(entries) and not problems,
            "path": str(path),
            "detail": {
                "entries": len(entries),
                "verified": verified,
                "problems": problems[:20],
            },
        }
    )
    checks.append(
        {
            "name": "math worklog has at least one verified derivation",
            "passed": verified >= 1,
            "path": str(path),
            "detail": f"{verified} verified entries",
        }
    )
    return checks


def _paper_shape_checks(root: Path) -> list[dict[str, Any]]:
    main_tex = root / "paper" / "main.tex"
    if not main_tex.is_file():
        return []
    text = _expand_tex(root, read_text(main_tex))
    document_match = re.search(r"\\begin\s*\{document\}", text)
    if document_match:
        text = text[document_match.end() :]
    headings = _tex_headings(text)
    blocks = _top_level_blocks(text, headings)
    checks: list[dict[str, Any]] = []

    restatement = [(item, body) for item, body in blocks if RESTATEMENT_HEADING_RE.search(item["title"])]
    if not restatement:
        checks.append(
            {
                "name": "problem restatement is at most one page",
                "passed": False,
                "path": str(main_tex),
                "detail": {"reason": "no problem-restatement section was found"},
            }
        )
    else:
        item, body = restatement[0]
        chars = _visible_chars(body)
        equations = len(DISPLAY_MATH_RE.findall(body))
        estimated = chars / 1100.0 + equations * 0.12
        checks.append(
            {
                "name": "problem restatement is at most one page",
                "passed": estimated <= 1.15,
                "path": str(main_tex),
                "detail": {
                    "section": item["title"],
                    "visible_characters": chars,
                    "display_equations": equations,
                    "estimated_pages": round(estimated, 2),
                    "limit_pages": 1.0,
                },
            }
        )

    assumptions = [(item, body) for item, body in blocks if ASSUMPTION_HEADING_RE.search(item["title"])]
    if not assumptions:
        checks.append(
            {
                "name": "assumptions are a short bulleted list",
                "passed": False,
                "path": str(main_tex),
                "detail": {"reason": "no assumptions section was found"},
            }
        )
    else:
        item, body = assumptions[0]
        item_match = re.search(
            r"\\begin\s*\{(?:itemize|enumerate)\}(.*?)\\end\s*\{(?:itemize|enumerate)\}",
            body,
            re.S,
        )
        items = [] if not item_match else [
            re.sub(r"\s+", " ", part).strip()
            for part in re.split(r"\\item\b", item_match.group(1))
            if part.strip()
        ]
        lengths = [_visible_chars(part) for part in items]
        average = (sum(lengths) / len(lengths)) if lengths else 0.0
        prose = body if not item_match else body.replace(item_match.group(0), "")
        checks.append(
            {
                "name": "assumptions are a short bulleted list",
                "passed": bool(items) and len(items) <= 6 and max(lengths) <= 180 and average <= 120 and _visible_chars(prose) <= 220,
                "path": str(main_tex),
                "detail": {
                    "section": item["title"],
                    "bullet_items": len(items),
                    "max_item_characters": max(lengths) if lengths else 0,
                    "average_item_characters": round(average, 1),
                    "prose_characters_outside_list": _visible_chars(prose),
                    "limits": {"items": 6, "max_item": 180, "average_item": 120, "prose": 220},
                },
            }
        )

    questions = [(item, body) for item, body in blocks if QUESTION_HEADING_RE.search(item["title"])]
    if not questions:
        checks.append(
            {
                "name": "each question has its own model section",
                "passed": True,
                "status": "not_applicable",
                "path": str(main_tex),
                "detail": {"reason": "no per-question section headings were found"},
            }
        )
    else:
        missing = []
        for item, body in questions:
            subsection_titles = [
                heading["title"]
                for heading in headings
                if heading["level"] == "subsection"
                and heading["start"] >= item["start"]
                and heading["start"] < item["start"] + len(body)
            ]
            has_model = any(MODEL_HEADING_RE.search(title) for title in subsection_titles) or bool(
                DISPLAY_MATH_RE.search(body)
            )
            if not has_model:
                missing.append(item["title"])
        checks.append(
            {
                "name": "each question has its own model section",
                "passed": not missing,
                "path": str(main_tex),
                "detail": {"questions": [item["title"] for item, _ in questions], "without_model": missing},
            }
        )

    body_for_bold = ABSTRACT_BLOCK_RE.sub("", text)
    for item, block in blocks:
        if re.search(r"摘\s*要|Abstract", item["title"], re.I):
            body_for_bold = body_for_bold.replace(block, "")
        if REFERENCE_HEADING_RE.search(item["title"]):
            body_for_bold = body_for_bold.replace(block, "")
    bold_hits = [match.group(0) for match in BODY_BOLD_RE.finditer(body_for_bold)]
    checks.append(
        {
            "name": "paper body uses no bold emphasis",
            "passed": not bold_hits,
            "path": str(main_tex),
            "detail": {
                "bold_commands": bold_hits[:12],
                "count": len(bold_hits),
                "scope": "body sections only; abstract and appendix are excluded",
            },
        }
    )

    content_blocks = [
        (item, body) for item, body in blocks if not REFERENCE_HEADING_RE.search(item["title"])
    ]
    if len(content_blocks) < 2:
        checks.append(
            {
                "name": "paper ends with model validation then generalization",
                "passed": False,
                "path": str(main_tex),
                "detail": {"reason": "the paper has fewer than two content sections"},
            }
        )
    else:
        validation_index = next(
            (
                index
                for index, (item, _) in enumerate(content_blocks)
                if VALIDATION_HEADING_RE.search(item["title"])
            ),
            None,
        )
        generalization_index = next(
            (
                index
                for index, (item, _) in enumerate(content_blocks)
                if GENERALIZATION_HEADING_RE.search(item["title"])
            ),
            None,
        )
        order_ok = (
            validation_index is not None
            and generalization_index is not None
            and generalization_index == len(content_blocks) - 1
            and validation_index == generalization_index - 1
        )
        validation_body = content_blocks[validation_index][1] if validation_index is not None else ""
        per_question = len(QUESTION_HEADING_RE.findall(validation_body))
        has_result_evidence = bool(re.search(r"\\ref\s*\{|表\s*\d|图\s*\d|Table\s*\d|Figure\s*\d", validation_body)) and bool(
            re.search(r"\d", validation_body)
        )
        checks.append(
            {
                "name": "paper ends with model validation then generalization",
                "passed": order_ok and per_question >= max(1, len(questions)) and has_result_evidence,
                "path": str(main_tex),
                "detail": {
                    "content_sections": [item["title"] for item, _ in content_blocks],
                    "validation_section": content_blocks[validation_index][0]["title"] if validation_index is not None else None,
                    "generalization_section": content_blocks[generalization_index][0]["title"] if generalization_index is not None else None,
                    "validation_question_blocks": per_question,
                    "expected_question_blocks": max(1, len(questions)),
                    "validation_has_result_evidence": has_result_evidence,
                },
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
    if gate_profile(root) == "integrated":
        checks.extend(_math_worklog_checks(root))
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
    if gate_profile(root) == "integrated":
        checks.extend(_math_worklog_checks(root))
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
    if gate_profile(root) == "integrated" and isinstance(figures, list) and len(figures) >= 3:
        chart_types = [
            str(item.get("chart_type", "")).strip().lower()
            for item in figures
            if isinstance(item, dict) and str(item.get("chart_type", "")).strip()
        ]
        distinct = sorted(set(chart_types))
        dominant_share = (Counter(chart_types).most_common(1)[0][1] / len(chart_types)) if chart_types else 0.0
        checks.append(
            {
                "name": "figures use varied chart types",
                "passed": len(distinct) >= 3 and dominant_share <= 0.6,
                "path": str(manifest_path),
                "detail": {
                    "figures": len(figures),
                    "distinct_chart_types": distinct,
                    "dominant_type_share": round(dominant_share, 2),
                    "minimum_distinct_types": 3,
                    "maximum_dominant_share": 0.6,
                },
            }
        )
    if gate_profile(root) == "integrated" and isinstance(figures, list):
        diagram_result = validate_manifest_diagrams(manifest, style=load_json(style_path), root=root)
        if diagram_result["diagrams"]:
            checks.append(
                {
                    "name": "diagram layouts are declared and role-appropriate",
                    "passed": not diagram_result["problems"],
                    "path": str(manifest_path),
                    "detail": {
                        "diagrams": len(diagram_result["diagrams"]),
                        "layouts": diagram_result["layouts"],
                        "problems": diagram_result["problems"][:8],
                        "warnings": diagram_result["warnings"][:8],
                    },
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


def _paper_has_citations(paper_dir: Path) -> bool:
    sources = [paper_dir / "main.tex", *list((paper_dir / "sections").glob("*.tex"))]
    paper_text = "\n".join(read_text(path) for path in sources if path.is_file())
    return bool(CITATION_RE.search(paper_text))


def _strip_tex_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())


def _emphasis_role(path: Path, text: str) -> str | None:
    heading = SECTION_HEADING_RE.search(text)
    identity = f"{path.stem} {heading.group(1) if heading else ''}"
    for role, pattern in EMPHASIS_ROLE_PATTERNS:
        if pattern.search(identity):
            return role
    return None


def _paper_emphasis_state(root: Path) -> dict[str, Any]:
    paper_dir = root / "paper"
    candidates = [
        paper_dir / "sections" / "abstract.tex",
        paper_dir / "abstract.tex",
        paper_dir / "main.tex",
    ]
    abstract_path = None
    abstract_text = ""
    for path in candidates:
        if not path.is_file():
            continue
        text = read_text(path)
        if (
            path.stem.lower() == "abstract"
            or re.search(r"摘(?:\s|~|\\[A-Za-z]+\s*)*要", text)
            or re.search(r"\\begin\s*\{abstract\}", text)
        ):
            abstract_path = path
            abstract_text = text
            break
    source_paths = [
        path
        for path in [paper_dir / "main.tex", *sorted((paper_dir / "sections").glob("*.tex"))]
        if path.is_file()
    ]
    raw_source_texts = {path: read_text(path) for path in source_paths}
    source_texts = {path: _strip_tex_comments(text) for path, text in raw_source_texts.items()}
    all_source_text = "\n".join(source_texts.values())
    all_raw_source_text = "\n".join(raw_source_texts.values())
    emphasized = bool(ABSTRACT_NUMBER_EMPHASIS_RE.search(abstract_text) or ABSTRACT_FORMULA_EMPHASIS_RE.search(abstract_text))
    requirements_text = json.dumps(
        load_json(root / "analysis" / "COMPETITION_REQUIREMENTS.json"), ensure_ascii=False
    )
    prohibited = bool(
        "% paper-emphasis: prohibited" in all_raw_source_text.lower()
        or "% abstract-emphasis: prohibited" in all_raw_source_text.lower()
        or re.search(r'"(?:paper_emphasis|abstract_emphasis)"\s*:\s*"prohibited"', requirements_text, re.IGNORECASE)
        or EMPHASIS_PROHIBITION_RE.search(requirements_text)
    )

    body_paths: list[Path] = []
    present_roles: set[str] = set()
    emphasized_body_paths: list[Path] = []
    emphasized_roles: set[str] = set()
    for path, text in source_texts.items():
        if path == abstract_path:
            continue
        role = _emphasis_role(path, text)
        if role is None:
            continue
        body_paths.append(path)
        present_roles.add(role)
        if EMPHASIS_RE.search(text):
            emphasized_body_paths.append(path)
            emphasized_roles.add(role)

    return {
        "abstract_path": abstract_path,
        "abstract_emphasized": emphasized,
        "prohibited": prohibited,
        "body_roles_present": sorted(present_roles),
        "body_roles_emphasized": sorted(emphasized_roles),
        "body_paths": [str(path) for path in body_paths],
        "emphasized_body_paths": [str(path) for path in emphasized_body_paths],
    }


def _table_of_contents_policy(root: Path) -> tuple[str, dict[str, Any] | None]:
    data = load_json(root / "analysis" / "COMPETITION_REQUIREMENTS.json")
    if not isinstance(data, dict):
        return "unspecified", None
    for item in data.get("requirements", []):
        if not isinstance(item, dict):
            continue
        if item.get("field") != "table_of_contents" or item.get("status") != "confirmed":
            continue
        note = str(item.get("note", "")).lower()
        if any(token in note for token in ("forbid", "prohibit", "禁止", "不得")):
            return "prohibited", item
        if any(token in note for token in ("require", "mandatory", "必须", "要求")):
            return "required", item
    return "unspecified", None


def _layout_policy_checks(root: Path) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    main_tex = root / "paper" / "main.tex"
    if not main_tex.is_file():
        return checks
    raw = _strip_tex_comments(read_text(main_tex))
    sections = list((root / "paper" / "sections").glob("*.tex"))
    toc_present = bool(TOC_RE.search(raw))
    toc_policy, toc_rule = _table_of_contents_policy(root)
    toc_passed = (
        toc_policy == "required" and toc_present
        or toc_policy == "prohibited" and not toc_present
        or toc_policy == "unspecified" and not toc_present
    )
    checks.append(
        {
            "name": "table of contents follows supplied rules",
            "passed": toc_passed,
            "path": str(main_tex),
            "detail": {
                "detected": toc_present,
                "policy": toc_policy,
                "evidence": toc_rule.get("evidence") if isinstance(toc_rule, dict) else None,
                "default": "omit unless explicitly required",
            },
        }
    )

    start_match = re.search(r"\\pagenumbering\s*\{\s*arabic\s*\}", raw)
    end_match = re.search(
        r"\\(?:bibliography|printbibliography|begin\s*\{thebibliography\})|\\section\*?\s*\{参考文献\}",
        raw,
    )
    body_start = start_match.end() if start_match else 0
    abstract_end = re.search(r"\\end\s*\{\s*abstract\s*\}", raw[start_match.end() if start_match else 0 :], re.I)
    if abstract_end:
        abstract_absolute_end = (start_match.end() if start_match else 0) + abstract_end.end()
        first_body_break = FORCED_BREAK_RE.search(raw, abstract_absolute_end)
        body_start = first_body_break.end() if first_body_break else abstract_absolute_end
    body_raw = raw[body_start : end_match.start() if end_match else len(raw)]
    body_source_texts = [_strip_tex_comments(body_raw)]
    for input_match in re.finditer(r"\\(?:input|include)\s*\{\s*([^{}]+?)\s*\}", body_raw):
        relative = input_match.group(1).strip()
        candidate = root / "paper" / relative
        if not candidate.suffix:
            candidate = candidate.with_suffix(".tex")
        if candidate.is_file():
            body_source_texts.append(_strip_tex_comments(read_text(candidate)))
    body_text = "\n".join(body_source_texts)
    break_count = len(FORCED_BREAK_RE.findall(body_text))
    requirements = load_json(root / "analysis" / "COMPETITION_REQUIREMENTS.json")
    page_break_required = False
    if isinstance(requirements, dict):
        for item in requirements.get("requirements", []):
            if not isinstance(item, dict) or item.get("status") != "confirmed":
                continue
            if item.get("field") in {"page_breaks", "chapter_page_breaks", "body_page_layout"}:
                note = str(item.get("note", "")).lower()
                if any(token in note for token in ("require", "mandatory", "必须", "要求")):
                    page_break_required = True
                    break
    max_breaks = 16 if page_break_required else 1
    checks.append(
        {
            "name": "body uses continuous layout without page padding",
            "passed": break_count <= max_breaks,
            "path": str(main_tex),
            "detail": {
                "forced_body_breaks": break_count,
                "allowed_without_rule": max_breaks,
                "policy": "explicit template breaks" if page_break_required else "continuous body",
                "note": "One break may separate the body from references; extra breaks must not be used to fill pages.",
            },
        }
    )
    return checks


def _format_authority_state(root: Path) -> tuple[bool, dict[str, Any]]:
    """Return whether the user has confirmed layout authority with real evidence."""
    authority_path = root / "analysis" / "FORMAT_AUTHORITY.json"
    authority = load_json(authority_path)
    confirmed = (
        isinstance(authority, dict)
        and authority.get("status") == "confirmed"
        and authority.get("confirmed_by") == "user"
    )
    evidence_ok = False
    evidence_detail: dict[str, Any] = {
        "user_response": False,
        "template_file": False,
        "committee_rule_files": [],
    }
    if isinstance(authority, dict):
        user_response = str(authority.get("user_response", "")).strip()
        template = authority.get("template")
        template_ok = False
        template_path_value = (
            template.get("path") if isinstance(template, dict) else template if isinstance(template, str) else None
        )
        if template_path_value:
            template_path = root / str(template_path_value)
            template_ok = template_path.is_file() and template_path.stat().st_size > 0
        rules = authority.get("committee_rules", [])
        rule_paths: list[str] = []
        if isinstance(rules, list):
            for item in rules:
                rule_path_value = (
                    item.get("path") if isinstance(item, dict) else item if isinstance(item, str) else None
                )
                if rule_path_value:
                    candidate = root / str(rule_path_value)
                    if candidate.is_file() and candidate.stat().st_size > 0:
                        rule_paths.append(str(rule_path_value))
        evidence_ok = bool(user_response or template_ok or rule_paths)
        evidence_detail = {
            "user_response": bool(user_response),
            "template_file": template_ok,
            "committee_rule_files": rule_paths,
        }
    detail = {
        "status": authority.get("status") if isinstance(authority, dict) else None,
        "confirmed_by": authority.get("confirmed_by") if isinstance(authority, dict) else None,
        "evidence": evidence_detail,
        "confirmed_by_user": confirmed,
        "has_user_evidence": evidence_ok,
        "required": (
            "The user must answer the layout/format questions or supply a current "
            "template or organizer rules before writing or compilation. The assistant "
            "must not confirm format authority on the user's behalf."
        ),
    }
    return confirmed and evidence_ok, detail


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

    authority_path = root / "analysis" / "FORMAT_AUTHORITY.json"
    authority_ok, authority_detail = _format_authority_state(root)
    checks.append(
        {
            "name": "user-confirmed format authority exists before writing",
            "passed": authority_ok,
            "path": str(authority_path),
            "detail": authority_detail,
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

    checks.extend(_layout_policy_checks(root))

    emphasis = _paper_emphasis_state(root)
    abstract_path = emphasis["abstract_path"]
    if abstract_path is not None:
        if emphasis["prohibited"]:
            checks.append(
                {
                    "name": "paper emphasis follows the supplied prohibition",
                    "passed": True,
                    "status": "not_applicable",
                    "detail": "Supplied rules or a source marker prohibit paper and abstract emphasis.",
                }
            )
        else:
            checks.append(
                {
                    "name": "abstract highlights a decisive result or key formula",
                    "passed": emphasis["abstract_emphasized"],
                    "path": str(abstract_path),
                    "detail": "Expected restrained emphasis such as \\textbf{123.45} or a key \\mathbf/\\bm formula unless prohibited.",
                }
            )
            roles_present = set(emphasis["body_roles_present"])
            roles_emphasized = set(emphasis["body_roles_emphasized"])
            missing_roles = sorted(roles_present - roles_emphasized)
            checks.append(
                {
                    "name": "paper body emphasis marks decisive evidence",
                    "passed": bool(emphasis["emphasized_body_paths"]),
                    "detail": {
                        "roles_present": sorted(roles_present),
                        "roles_emphasized": sorted(roles_emphasized),
                        "files": emphasis["emphasized_body_paths"],
                    },
                }
            )
            checks.append(
                {
                    "name": "paper emphasis covers every substantive argument role",
                    "passed": not missing_roles,
                    "detail": {
                        "roles_present": sorted(roles_present),
                        "roles_emphasized": sorted(roles_emphasized),
                        "missing_roles": missing_roles,
                    },
                }
            )

    has_citation = _paper_has_citations(paper_dir)
    bib_path = paper_dir / "references.bib"
    audit_path = root / "references" / "LITERATURE_AUDIT.json"
    audit = load_json(audit_path)
    literature_ok = isinstance(audit, dict) and audit.get("passed") is True
    if has_citation:
        checks.append(
            {
                "name": "referenced paper has BibTeX source",
                "passed": bib_path.is_file(),
                "path": str(bib_path),
            }
        )
        checks.append(
            {
                "name": "strict literature audit passed",
                "passed": literature_ok,
                "path": str(audit_path),
            }
        )
        if literature_ok:
            mode = audit.get("mode", {}) if isinstance(audit.get("mode"), dict) else {}
            checks.append(
                {
                    "name": "literature audit used strict mode",
                    "passed": mode.get("strict") is True and mode.get("online") == "required",
                    "detail": mode,
                }
            )
    elif allow_no_literature:
        checks.append(
            {
                "name": "literature verification not applicable (no cited sources)",
                "passed": True,
                "status": "not_applicable",
                "detail": "No manuscript citation keys were found; no literature existence claim is made.",
            }
        )
    else:
        checks.append(
            {
                "name": "literature verification declaration is explicit",
                "passed": False,
                "status": "failed",
                "detail": "No citation keys were found. Rerun with --allow-no-literature to record not-applicable status.",
            }
        )
    if gate_profile(root) == "integrated":
        checks.extend(_paper_shape_checks(root))
    return checks


def _check_compile(root: Path, allow_no_literature: bool) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    authority_path = root / "analysis" / "FORMAT_AUTHORITY.json"
    authority_confirmed, authority_detail = _format_authority_state(root)
    checks.append(
        {
            "name": "format authority is user-confirmed before compilation",
            "passed": authority_confirmed,
            "path": str(authority_path),
            "detail": authority_detail,
        }
    )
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
    if pdf_ok:
        from page_layout_check import audit as audit_page_layout

        layout = audit_page_layout(root, strict=True)
        applicable = layout["status"] not in {"unavailable", "unreadable"}
        entry: dict[str, Any] = {
            "name": "no half-empty pages or float voids in the final PDF",
            "passed": layout["passed"] or not applicable,
            "path": str(root / "audit" / "PAGE_LAYOUT.json"),
            "detail": (
                f"{layout['summary']['problems']} problems on "
                f"{layout['summary']['flagged_pages']} pages, body "
                f"{layout['body']['start']}-{layout['body']['end']}, "
                f"median ink {layout['body']['median_density']}"
                if applicable
                else layout["status"]
            ),
        }
        if not applicable:
            entry["status"] = "not_applicable"
        elif layout["problems"]:
            entry["problems"] = layout["problems"][:5]
        checks.append(entry)

        from paper_typography_check import audit as audit_typography

        typography = audit_typography(root, strict=True)
        typography_applicable = typography["status"] not in {"unavailable", "unreadable"}
        typography_entry: dict[str, Any] = {
            "name": "title present and abstract font matches body",
            "passed": typography["passed"] or not typography_applicable,
            "path": str(root / "audit" / "TYPOGRAPHY.json"),
            "detail": (
                f"body {typography['body_size']}pt, abstract {typography['abstract_size']}pt, "
                f"title {typography['title_size']}pt"
                if typography_applicable
                else typography["status"]
            ),
        }
        if not typography_applicable:
            typography_entry["status"] = "not_applicable"
        elif typography["problems"]:
            typography_entry["problems"] = typography["problems"][:5]
        checks.append(typography_entry)

    audit_path = root / "references" / "LITERATURE_AUDIT.json"
    audit = load_json(audit_path)
    literature_ok = isinstance(audit, dict) and audit.get("passed") is True
    has_citation = _paper_has_citations(root / "paper")
    if has_citation:
        checks.append(
            {
                "name": "final literature audit passed",
                "passed": literature_ok,
                "path": str(audit_path),
            }
        )
    elif allow_no_literature:
        checks.append(
            {
                "name": "final literature verification not applicable (no cited sources)",
                "passed": True,
                "status": "not_applicable",
                "detail": "No manuscript citation keys were found; the empty literature audit is not treated as a pass.",
            }
        )
    else:
        checks.append(
            {
                "name": "final literature declaration is explicit",
                "passed": False,
                "status": "failed",
                "detail": "No citation keys were found. Rerun with --allow-no-literature to record not-applicable status.",
            }
        )
    if has_citation and literature_ok:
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


def _check_similarity(root: Path) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    report_path = root / "references" / "SIMILARITY_AUDIT.json"
    audit = load_json(report_path)
    audit_ok = isinstance(audit, dict) and audit.get("kind") == "local_text_similarity_screening"
    checks.append({"name": "local similarity audit exists", "passed": audit_ok, "path": str(report_path)})
    if not audit_ok:
        return checks

    local_ok = (
        audit.get("local_only") is True
        and audit.get("network_access") is False
        and audit.get("external_service_called") is False
    )
    checks.append(
        {
            "name": "similarity audit is local-only and called no external service",
            "passed": local_ok,
            "detail": {
                "local_only": audit.get("local_only"),
                "network_access": audit.get("network_access"),
                "external_service_called": audit.get("external_service_called"),
            },
        }
    )

    threshold = audit.get("threshold_percent")
    threshold_ok = (
        audit.get("threshold_source") == "user_specified"
        and audit.get("threshold_explicit") is True
        and isinstance(threshold, (int, float))
        and not isinstance(threshold, bool)
        and 0 <= float(threshold) <= 100
    )
    checks.append(
        {
            "name": "similarity threshold was explicitly supplied by the user",
            "passed": threshold_ok,
            "detail": {"threshold_percent": threshold, "threshold_source": audit.get("threshold_source")},
        }
    )

    metrics = audit.get("metrics")
    metrics = metrics if isinstance(metrics, dict) else {}
    external = metrics.get("external_similarity_percent")
    max_source = metrics.get("max_source_similarity_percent")
    metrics_ok = all(
        isinstance(value, (int, float)) and not isinstance(value, bool)
        for value in (external, max_source)
    )
    checks.append(
        {
            "name": "similarity metrics are present",
            "passed": metrics_ok,
            "detail": metrics,
        }
    )
    within_threshold = (
        metrics_ok
        and threshold_ok
        and float(external) <= float(threshold)
        and float(max_source) <= float(threshold)
    )
    checks.append(
        {
            "name": "external and single-source similarity are within the user threshold",
            "passed": within_threshold,
            "detail": {
                "external_similarity_percent": external,
                "max_source_similarity_percent": max_source,
                "threshold_percent": threshold,
            },
        }
    )
    checks.append(
        {
            "name": "similarity audit reports passed",
            "passed": audit.get("passed") is True and within_threshold and local_ok and threshold_ok,
            "path": str(report_path),
        }
    )

    pdf_path = root / "paper" / "main.pdf"
    candidate_value = str(audit.get("candidate", ""))
    candidate_path = Path(candidate_value).resolve() if candidate_value else None
    candidate_matches = bool(candidate_path and pdf_path.is_file() and candidate_path == pdf_path.resolve())
    checks.append(
        {
            "name": "similarity candidate is the final PDF",
            "passed": candidate_matches,
            "detail": {"candidate": candidate_value, "final_pdf": str(pdf_path)},
        }
    )
    inventory = audit.get("candidate_inventory", [])
    inventory_rows = inventory if isinstance(inventory, list) else []
    pdf_sha = sha256_file(pdf_path) if pdf_path.is_file() else ""
    hash_matches = any(
        isinstance(row, dict) and str(row.get("sha256", "")) == pdf_sha and pdf_sha
        for row in inventory_rows
    )
    checks.append(
        {
            "name": "similarity audit hash matches the final PDF",
            "passed": hash_matches,
            "detail": pdf_sha,
        }
    )
    checks.append(
        {
            "name": "similarity audit is newer than the final PDF",
            "passed": _fresh(report_path, [pdf_path]),
            "path": str(report_path),
        }
    )
    limitations = audit.get("limitations", [])
    checks.append(
        {
            "name": "similarity audit states local-corpus limitations",
            "passed": isinstance(limitations, list) and bool(limitations),
            "detail": limitations,
        }
    )
    unreadable = audit.get("unreadable_reference_files")
    checks.append(
        {
            "name": "all local reference files yielded screenable text",
            "passed": isinstance(unreadable, list) and not unreadable,
            "detail": unreadable,
        }
    )
    return checks


CHECKS: dict[str, Callable[[], list[dict[str, Any]]]] = {}


def _integrated_writing_gate_checks(root: Path) -> list[dict[str, Any]]:
    checks = claim_trace_checks(root)
    checks.extend(ledger_checks(root))
    for gate in ("mathproof", "cross", "rubric", "repair"):
        checks.extend(gate_verdict_checks(root, gate, require_pass=True))
    checks.extend(repair_resolution_checks(root))
    return checks


def _integrated_compile_gate_checks(root: Path) -> list[dict[str, Any]]:
    checks = gate_verdict_checks(root, "format", require_pass=True)
    checks.extend(gate_verdict_checks(root, "verify", require_pass=True))
    checks.extend(repair_resolution_checks(root))
    return checks


def _integrated_delivery_gate_checks(root: Path) -> list[dict[str, Any]]:
    checks = gate_verdict_checks(root, "delivery", require_pass=True)
    checks.extend(repair_resolution_checks(root))
    return checks


def run_stage(
    root: Path,
    stage: str,
    *,
    allow_no_figures: bool = False,
    allow_no_literature: bool = False,
) -> list[dict[str, Any]]:
    profile = gate_profile(root)
    if profile == "invalid":
        return [
            {
                "name": "project gate profile is valid",
                "passed": False,
                "detail": "PROJECT_STATE.json gate_profile must be integrated or legacy",
            }
        ]
    if profile == "integrated" and stage != "intake":
        preflight = preflight_checks(root)
        if not all(check.get("passed") for check in preflight):
            return preflight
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
        checks = _check_writing(root, allow_no_literature)
        if profile == "integrated":
            checks.extend(_integrated_writing_gate_checks(root))
        return checks
    if stage == "compile":
        checks = _check_compile(root, allow_no_literature)
        if profile == "integrated":
            checks.extend(_integrated_compile_gate_checks(root))
        return checks
    if stage == "similarity":
        checks = _check_similarity(root)
        if profile == "integrated":
            checks.extend(_integrated_delivery_gate_checks(root))
        return checks
    if stage in GATES:
        checks = gate_verdict_checks(root, stage, require_pass=True)
        checks.extend(ledger_checks(root))
        checks.extend(repair_resolution_checks(root))
        return checks
    raise ValueError(f"unknown stage: {stage}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument(
        "--stage",
        required=True,
        choices=[
            "intake",
            "analysis",
            "modeling",
            "implementation",
            "figures",
            "writing",
            "compile",
            "similarity",
            "all",
            *GATES,
        ],
    )
    parser.add_argument("--allow-no-figures", action="store_true")
    parser.add_argument("--allow-no-literature", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()

    stages = (
        ["intake", "analysis", "modeling", "implementation", "figures", "writing", "compile", "similarity"]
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
    not_applicable = [check for check in all_checks if check.get("status") == "not_applicable"]
    passed = [check for check in all_checks if check.get("passed") and check.get("status") != "not_applicable"]
    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "root": str(root),
        "stage": args.stage,
        "passed": not failed,
        "summary": {
            "checks": len(all_checks),
            "passed": len(passed),
            "not_applicable": len(not_applicable),
            "failed": len(failed),
        },
        "checks": all_checks,
    }
    report_path = root / "audit" / "WORKFLOW_CHECK.json"
    write_json_atomic(report_path, report)
    print(
        f"workflow_check[{args.stage}]: {'PASS' if report['passed'] else 'FAIL'} "
        f"({report['summary']['passed']} passed, {report['summary']['not_applicable']} not applicable, "
        f"{report['summary']['failed']} failed / {report['summary']['checks']} checks)"
    )
    for check in failed:
        print(f"  FAIL [{check['stage']}] {check['name']}: {check.get('path') or check.get('detail') or ''}")
    print(f"  report: {report_path}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

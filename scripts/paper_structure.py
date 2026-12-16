#!/usr/bin/env python3
"""Profile, aggregate, plan, and audit the argument structure of a paper.

The auditor separates official formatting constraints from corpus-derived
maturity observations. A page count or figure density never becomes a hard rule
unless the caller supplies that rule explicitly.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from common import load_json, read_text, utc_now, write_json_atomic


SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CATALOG = SKILL_ROOT / "assets" / "PROBLEM_TYPE_CATALOG.json"
PAGE_BREAK = re.compile(r"(?m)^\s*<!--\s*page-break\s*-->\s*$")
MARKDOWN_HEADING = re.compile(r"^\s*(#{1,6})\s*(.+?)\s*$")
LATEX_HEADING = re.compile(r"^\s*\\(section|subsection|subsubsection)\*?\s*\{([^{}]+)\}")
NUMBERED_HEADING = re.compile(
    r"^\s*(?:第[一二三四五六七八九十百]+[章节]|"
    r"[一二三四五六七八九十]+[、.．]|"
    r"\d{1,2}(?:\.\d{1,2}){0,3}[、.．\s])"
    r"\s*([^\n]{2,90})$"
)
FIGURE_CAPTION = re.compile(r"^\s*(?:图|figure)\s*([A-Za-z]?\d+(?:[.\-–]\d+)*)\s*[:：.、\-]?\s*(.*)$", re.I)
TABLE_CAPTION = re.compile(r"^\s*(?:表|table)\s*([A-Za-z]?\d+(?:[.\-–]\d+)*)\s*[:：.、\-]?\s*(.*)$", re.I)
QUESTION_RE = re.compile(r"(?:问题|question)\s*([一二三四五六七八九十1-9])", re.I)
TEXTUAL_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fffA-Za-z]")

ROLE_ORDER = (
    "abstract",
    "references",
    "appendix",
    "assumptions_and_scope",
    "data_and_assumptions",
    "validation",
    "sensitivity",
    "limitations",
    "solution_method",
    "model_formulation",
    "results_and_mechanism",
    "problem_framing",
)

ROLE_KEYWORDS = {
    "abstract": ("摘要", "abstract"),
    "references": ("参考文献", "references", "bibliography"),
    "appendix": ("附录", "appendix", "支撑材料", "程序清单"),
    "assumptions_and_scope": ("模型假设", "基本假设", "假设", "适用边界", "assumptions"),
    "data_and_assumptions": ("数据预处理", "数据清洗", "数据说明", "特征工程", "data preprocessing", "data audit"),
    "validation": ("验证", "检验", "误差分析", "可靠性分析", "收敛性", "残差", "校准", "validation", "diagnostic"),
    "sensitivity": ("灵敏度", "敏感性", "鲁棒性", "稳健性", "sensitivity", "robustness"),
    "limitations": ("模型评价", "模型优缺点", "局限", "不足", "适用性", "limitations", "strengths and weaknesses"),
    "solution_method": ("求解", "算法", "数值方法", "计算方法", "优化算法", "solution", "algorithm", "solver"),
    "model_formulation": ("模型建立", "模型构建", "数学模型", "控制方程", "关系模型", "概率模型", "model formulation", "governing equation"),
    "results_and_mechanism": ("结果", "分析与讨论", "机制", "结果分析", "results", "discussion"),
    "problem_framing": ("问题重述", "问题分析", "问题背景", "任务分析", "problem analysis", "problem framing"),
}

ROLE_LABELS = {
    "problem_framing": "problem framing and decisive conflict",
    "assumptions_and_scope": "scientific assumptions and valid regime",
    "data_and_assumptions": "data construction, leakage, and empirical assumptions",
    "model_formulation": "model derivation and reduction justification",
    "solution_method": "solution method, convergence, and feasibility",
    "validation": "validation against baselines, limits, residuals, or held-out data",
    "results_and_mechanism": "results, comparison, mechanism, and consequence",
    "sensitivity": "parameter, scenario, or distribution sensitivity",
    "limitations": "limitations, generalization boundary, and overclaim control",
    "references": "verified references and claim locators",
    "appendix": "reproducibility appendix",
}


@dataclass
class PageText:
    number: int
    text: str


@dataclass
class SectionRecord:
    heading: str
    page: int
    level: int
    role: str
    roles: list[str] = field(default_factory=list)
    figures: list[str] = field(default_factory=list)
    tables: list[str] = field(default_factory=list)
    end_page: int | None = None


def _clean_heading(value: str) -> str:
    value = re.sub(r"\\[a-zA-Z]+\*?", " ", value)
    value = value.replace("$", "").replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", value).strip(" .:：-")


def _heading(line: str) -> tuple[int, str] | None:
    stripped = line.strip()
    if not stripped or len(stripped) > 120:
        return None
    compact = re.sub(r"\s+", "", stripped)
    if compact.startswith(("关键词", "关键字", "keywords", "keywords:")):
        return None
    if compact in {"摘要", "Abstract", "ABSTRACT", "关键词", "关键字"}:
        return 1, compact
    match = MARKDOWN_HEADING.match(stripped)
    if match:
        return len(match.group(1)), _clean_heading(match.group(2))
    match = LATEX_HEADING.match(stripped)
    if match:
        level = {"section": 1, "subsection": 2, "subsubsection": 3}[match.group(1)]
        return level, _clean_heading(match.group(2))
    match = NUMBERED_HEADING.match(stripped)
    if match:
        title = _clean_heading(match.group(1))
        if len(TEXTUAL_RE.findall(title)) >= 2:
            return 1, title
        return None
    if (
        len(stripped) <= 70
        and ".py" not in stripped.lower()
        and not stripped.startswith(("#", "/", "\\"))
        and classify_role(stripped)
        and len(TEXTUAL_RE.findall(stripped)) >= 3
    ):
        return 1, _clean_heading(stripped)
    return None


def classify_role(heading: str) -> str | None:
    roles = classify_roles(heading)
    return roles[0] if roles else None


def classify_roles(heading: str) -> list[str]:
    lowered = re.sub(r"\s+", "", heading).lower()
    roles: list[str] = []
    for role in ROLE_ORDER:
        for keyword in ROLE_KEYWORDS[role]:
            if re.sub(r"\s+", "", keyword).lower() in lowered:
                roles.append(role)
                break
    return roles


def _page_from_json(path: Path) -> tuple[list[PageText], bool, list[int] | None]:
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_pages = data.get("pages")
    if not isinstance(raw_pages, list) or not raw_pages:
        raise ValueError(f"OCR JSON has no pages: {path}")
    pages: list[PageText] = []
    for index, item in enumerate(raw_pages, start=1):
        text = ""
        choices = item.get("choices") or []
        if choices and isinstance(choices[0], dict):
            message = choices[0].get("message") or {}
            text = str(message.get("content") or "")
        if not text.strip():
            blocks = ((item.get("ocr") or {}).get("blocks") or [])
            text = "\n".join(str(block.get("content") or "") for block in blocks)
        pages.append(PageText(index, text))
    page_map = None
    manifest_path = path.with_name("SLICE_MANIFEST.json")
    if manifest_path.is_file():
        manifest = load_json(manifest_path, {})
        selected = manifest.get("selected_pages") if isinstance(manifest, dict) else None
        if isinstance(selected, list) and len(selected) == len(pages):
            page_map = [int(value) for value in selected]
            pages = [PageText(page_map[index - 1], item.text) for index, item in enumerate(pages, start=1)]
    return pages, True, page_map


def _page_from_markdown(path: Path) -> tuple[list[PageText], bool, None]:
    text = read_text(path)
    chunks = PAGE_BREAK.split(text)
    page_aware = len(chunks) > 1
    return [PageText(index + 1, chunk) for index, chunk in enumerate(chunks)], page_aware, None


def _page_from_pdf(path: Path) -> tuple[list[PageText], bool, None]:
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:
        raise RuntimeError("PDF page profiling requires pypdfium2") from exc
    pdf = pdfium.PdfDocument(str(path))
    pages = [
        PageText(index + 1, pdf[index].get_textpage().get_text_range())
        for index in range(len(pdf))
    ]
    return pages, True, None


def _page_from_tex(path: Path) -> tuple[list[PageText], bool, None]:
    text = read_text(path)
    chunks = re.split(r"\\(?:newpage|clearpage|pagebreak)\b", text)
    page_aware = len(chunks) > 1
    return [PageText(index + 1, chunk) for index, chunk in enumerate(chunks)], page_aware, None


def load_pages(path: Path, page_map_path: Path | None = None) -> tuple[list[PageText], bool]:
    path = path.resolve()
    suffix = path.suffix.lower()
    if suffix == ".json":
        pages, aware, embedded_map = _page_from_json(path)
    elif suffix in {".md", ".txt"}:
        pages, aware, embedded_map = _page_from_markdown(path)
    elif suffix == ".pdf":
        pages, aware, embedded_map = _page_from_pdf(path)
    elif suffix == ".tex":
        pages, aware, embedded_map = _page_from_tex(path)
    else:
        raise ValueError(f"unsupported structure input: {path}")

    requested_map = embedded_map
    if page_map_path:
        manifest = load_json(page_map_path, {})
        selected = manifest.get("selected_pages") if isinstance(manifest, dict) else None
        if not isinstance(selected, list) or len(selected) != len(pages):
            raise ValueError(f"page map length does not match content pages: {page_map_path}")
        requested_map = [int(value) for value in selected]
    if requested_map:
        pages = [PageText(requested_map[index], page.text) for index, page in enumerate(pages)]
    return pages, aware


def _caption_counts(pages: Iterable[PageText]) -> tuple[dict[str, list[int]], dict[str, list[int]]]:
    figures: dict[str, list[int]] = {}
    tables: dict[str, list[int]] = {}
    for page in pages:
        for line in page.text.splitlines():
            cleaned = line.strip().lstrip("#*_ ").rstrip("*_ ")
            match = FIGURE_CAPTION.match(cleaned)
            if match:
                figures.setdefault(match.group(1), []).append(page.number)
            match = TABLE_CAPTION.match(cleaned)
            if match:
                tables.setdefault(match.group(1), []).append(page.number)
    return figures, tables


def _section_records(pages: list[PageText]) -> list[SectionRecord]:
    records: list[SectionRecord] = []
    for page in pages:
        for line in page.text.splitlines():
            heading = _heading(line)
            if not heading:
                continue
            level, title = heading
            roles = classify_roles(title)
            records.append(SectionRecord(title, page.number, level, roles[0] if roles else "other", roles))
    for index, record in enumerate(records):
        if index + 1 < len(records):
            record.end_page = records[index + 1].page
        else:
            record.end_page = pages[-1].number if pages else record.page
    return records


def _question_coverage(pages: Iterable[PageText]) -> dict[str, int]:
    aliases = {"一": "1", "二": "2", "三": "3", "四": "4", "五": "5", "六": "6", "七": "7", "八": "8", "九": "9"}
    coverage: dict[str, int] = {}
    for page in pages:
        for raw in QUESTION_RE.findall(page.text):
            key = aliases.get(raw, raw)
            if key.isdigit():
                coverage[key] = coverage.get(key, 0) + 1
    return dict(sorted(coverage.items(), key=lambda item: int(item[0])))


def _first_role_page(records: list[SectionRecord], role: str) -> int | None:
    return next((record.page for record in records if role in (record.roles or [record.role])), None)


def profile_paper(path: Path, page_map_path: Path | None = None, label: str | None = None) -> dict[str, Any]:
    pages, page_aware = load_pages(path, page_map_path)
    manifest_path = page_map_path or path.with_name("SLICE_MANIFEST.json")
    manifest = load_json(manifest_path, {}) if manifest_path.is_file() else {}
    original_total = manifest.get("total_visual_pages") if isinstance(manifest, dict) else None
    pages_total = int(original_total) if original_total else len(pages)
    all_records = _section_records(pages)
    figures, tables = _caption_counts(pages)

    abstract_page = _first_role_page(all_records, "abstract")
    reference_page = _first_role_page(all_records, "references")
    appendix_page = next(
        (
            record.page for record in all_records
            if record.role == "appendix"
            and record.level <= 2
            and (reference_page is None or record.page >= reference_page)
        ),
        None,
    )

    records = [
        record for record in all_records
        if appendix_page is None or record.page < appendix_page
    ]
    for record in records:
        record.figures = sorted(
            caption for caption, locations in figures.items()
            if any(record.page <= page <= (record.end_page or record.page) for page in locations)
        )
        record.tables = sorted(
            caption for caption, locations in tables.items()
            if any(record.page <= page <= (record.end_page or record.page) for page in locations)
        )

    body_candidates = [
        record for record in records
        if set(record.roles or [record.role]) - {"abstract", "references", "appendix", "other"}
        and (abstract_page is None or record.page > abstract_page)
    ]
    body_start = body_candidates[0].page if body_candidates else None
    body_end = len(pages)
    first_gap = None
    if body_start is not None:
        previous = body_start
        for page in pages:
            if page.number < body_start:
                continue
            if page.number > previous + 1:
                first_gap = previous + 1
                break
            previous = page.number
    if first_gap is not None:
        body_end = min(body_end, first_gap - 1)
    if reference_page is not None and reference_page > (body_start or 1):
        body_end = min(body_end, reference_page - 1)
    if appendix_page is not None and appendix_page >= (body_start or 1):
        body_end = min(body_end, appendix_page - 1 if appendix_page > (body_start or 1) else body_end)
    body_pages = max(0, body_end - body_start + 1) if page_aware and body_start else None
    page_sequence = [page.number for page in pages]
    contiguous_pages = all(
        right == left + 1 for left, right in zip(page_sequence, page_sequence[1:])
    )
    body_page_complete = bool(
        body_start
        and (
            contiguous_pages
            or (reference_page is not None and reference_page > body_start)
            or (appendix_page is not None and appendix_page > body_start)
        )
        and first_gap is None
    ) or bool(
        body_start
        and (
            (reference_page is not None and body_end < reference_page)
            or (appendix_page is not None and body_end < appendix_page)
        )
    )
    pre_appendix_pages = None
    if page_aware and body_start and (appendix_page is not None or contiguous_pages):
        main_content_end = appendix_page - 1 if appendix_page is not None else len(pages)
        pre_appendix_pages = max(0, main_content_end - body_start + 1)

    role_pages: dict[str, list[int]] = {}
    for record in records:
        for role in record.roles or [record.role]:
            if role != "other":
                role_pages.setdefault(role, []).append(record.page)
    role_pages = {key: sorted(set(value)) for key, value in role_pages.items()}

    question_coverage = _question_coverage(pages)
    body_figure_locations = [
        page for locations in figures.values() for page in locations
        if body_start is not None and body_start <= page <= body_end
    ]
    body_table_locations = [
        page for locations in tables.values() for page in locations
        if body_start is not None and body_start <= page <= body_end
    ]

    profile = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "label": label or path.stem,
        "path": str(path),
        "page_aware": page_aware,
        "page_sequence_contiguous": contiguous_pages,
        "pages_total": pages_total,
        "pages_profiled": len(pages),
        "page_range": [pages[0].number, pages[-1].number] if pages else [],
        "segments": {
            "abstract_page": abstract_page,
            "body_start": body_start,
            "body_end": body_end if body_start else None,
            "body_pages": body_pages,
            "body_page_complete": body_page_complete,
            "pre_appendix_pages": pre_appendix_pages,
            "references_page": reference_page,
            "appendix_page": appendix_page,
        },
        "sections": [
            {
                "heading": record.heading,
                "page": record.page,
                "end_page": record.end_page,
                "level": record.level,
                "role": record.role,
                "roles": record.roles,
                "figures": record.figures,
                "tables": record.tables,
            }
            for record in records
        ],
        "role_pages": role_pages,
        "figures": {
            "count": len(figures),
            "captions": sorted(figures),
            "page_locations": {key: value for key, value in sorted(figures.items())},
            "per_10_body_pages": round(len(body_figure_locations) * 10 / body_pages, 3) if body_pages else None,
        },
        "tables": {
            "count": len(tables),
            "captions": sorted(tables),
            "page_locations": {key: value for key, value in sorted(tables.items())},
            "per_10_body_pages": round(len(body_table_locations) * 10 / body_pages, 3) if body_pages else None,
        },
        "question_coverage": question_coverage,
        "diagnostics": {
            "heading_count": len(records),
            "body_role_count": len({role for record in records for role in (record.roles or [record.role]) if role != "other"}),
            "page_count_is_authoritative": page_aware,
            "profiled_page_count": len(pages),
            "source_total_page_count": pages_total,
            "character_count_not_used_as_page_proxy": True,
        },
    }
    return profile


def _quantile(values: list[float], probability: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    index = (len(ordered) - 1) * probability
    lower = math.floor(index)
    upper = math.ceil(index)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower)


def aggregate_profiles(paths: list[Path], problem_type: str) -> dict[str, Any]:
    sources = [load_json(path, {}) for path in paths]
    sources = [item for item in sources if isinstance(item, dict) and item.get("schema_version") == 1]
    if not sources:
        raise ValueError("no valid paper profiles")
    numeric: dict[str, list[float]] = {
        "pages_total": [],
        "body_pages": [],
        "figures_per_10_body_pages": [],
        "tables_per_10_body_pages": [],
    }
    for item in sources:
        numeric["pages_total"].append(float(item.get("pages_total") or 0))
        segments = item.get("segments", {})
        pages = segments.get("body_pages")
        if pages and segments.get("body_page_complete"):
            numeric["body_pages"].append(float(pages))
        figures = item.get("figures", {}).get("per_10_body_pages")
        if figures is not None:
            numeric["figures_per_10_body_pages"].append(float(figures))
        tables = item.get("tables", {}).get("per_10_body_pages")
        if tables is not None:
            numeric["tables_per_10_body_pages"].append(float(tables))
    summary = {
        key: {
            "n": len(values),
            "min": round(min(values), 3) if values else None,
            "p25": round(_quantile(values, 0.25), 3) if values else None,
            "median": round(_quantile(values, 0.5), 3) if values else None,
            "p75": round(_quantile(values, 0.75), 3) if values else None,
            "max": round(max(values), 3) if values else None,
        }
        for key, values in numeric.items()
    }
    roles: dict[str, int] = {}
    for item in sources:
        for role in item.get("role_pages", {}):
            roles[role] = roles.get(role, 0) + 1
    common_roles = sorted(role for role, count in roles.items() if count >= max(2, math.ceil(len(sources) * 0.6)))
    observed_roles = sorted(roles)
    return {
        "schema_version": 1,
        "generated_at": utc_now(),
        "problem_type": problem_type,
        "evidence_class": "corpus_observation",
        "not_a_formatting_rule": True,
        "evidence_strength": "provisional_single_source" if len(sources) == 1 else "cross_source",
        "sources": [
            {"label": item.get("label"), "path": item.get("path"), "pages_total": item.get("pages_total")}
            for item in sources
        ],
        "summary": summary,
        "common_argument_roles": common_roles,
        "observed_argument_roles": observed_roles,
        "cautions": [
            "Page ranges describe sampled award-display papers, not a mandated minimum.",
            "A body far below the same-type sampled range is an argument-density warning, not a formatting violation.",
            "A long body can still be procedural; compare argument roles and evidence density, not length alone.",
            "Use at least three papers from the same problem type before treating a pattern as stable.",
        ],
    }


def audit_profile(
    profile: dict[str, Any],
    problem_type: str | None = None,
    catalog_path: Path = DEFAULT_CATALOG,
    benchmark_path: Path | None = None,
    requirements_path: Path | None = None,
) -> dict[str, Any]:
    catalog = load_json(catalog_path, {})
    archetype = (catalog.get("archetypes") or {}).get(problem_type or "", {})
    required_roles = list(archetype.get("required_roles") or [
        "problem_framing",
        "model_formulation",
        "solution_method",
        "results_and_mechanism",
        "limitations",
    ])
    role_alias = {
        "assumptions_and_scope": "assumptions_and_scope",
        "data_and_assumptions": "data_and_assumptions",
        "results_and_mechanism": "results_and_mechanism",
    }
    present = set((profile.get("role_pages") or {}).keys())
    if "data_and_assumptions" in present:
        present.add("assumptions_and_scope")
    missing_roles = [
        role for role in required_roles
        if role_alias.get(role, role) not in present
        and role not in {"references", "appendix"}
    ]
    critical: list[str] = []
    warnings: list[str] = []
    recommendations: list[str] = []
    rule_checks: list[dict[str, Any]] = []
    if not profile.get("segments", {}).get("abstract_page"):
        critical.append("abstract heading was not detected")
    if not profile.get("segments", {}).get("body_pages"):
        warnings.append("authoritative page-segment detection is unavailable; compile a PDF before using page maturity metrics")
    if len(missing_roles) >= 2:
        critical.append("core argument roles are missing: " + ", ".join(missing_roles))
    elif missing_roles:
        warnings.append("argument roles not detected: " + ", ".join(missing_roles))
    if archetype and not (profile.get("figures", {}).get("count") or 0):
        warnings.append("no figure captions were detected for a problem type that normally needs visual evidence")
    if archetype and not (profile.get("tables", {}).get("count") or 0):
        warnings.append("no table captions were detected; exact values or parameter states may be under-documented")

    requirements = load_json(requirements_path, {}) if requirements_path else {}
    supplied_body_cap: int | None = None
    if isinstance(requirements, dict):
        limit_records = [
            item for item in requirements.get("requirements", [])
            if item.get("field") == "page_limit_value"
        ]
        for record in limit_records:
            source_class = str(record.get("source_class", "user_supplied_unclassified"))
            if source_class in {"corpus_observation", "fallback"}:
                warnings.append("a page limit was found in corpus/fallback material and is not treated as binding")
                continue
            try:
                limit = int(record.get("evidence", ["0"])[0])
            except (TypeError, ValueError, IndexError):
                warnings.append("page limit record has no numeric value")
                continue
            scope = str(record.get("scope", "unresolved"))
            observed = None
            if scope == "body":
                observed = profile.get("segments", {}).get("pre_appendix_pages")
                supplied_body_cap = limit if supplied_body_cap is None else min(supplied_body_cap, limit)
            rule_checks.append(
                {
                    "rule": "page_limit",
                    "source_class": source_class,
                    "scope": scope,
                    "limit": limit,
                    "observed_pages": observed,
                    "status": (
                        "pass" if observed is not None and observed <= limit
                        else "fail" if observed is not None
                        else "unresolved"
                    ),
                    "provenance": record.get("source"),
                    "note": record.get("note"),
                }
            )
            if observed is not None and observed > limit:
                critical.append(f"supplied page limit exceeded: {observed} > {limit} pages in scope {scope}")

    benchmark = load_json(benchmark_path, {}) if benchmark_path else None
    benchmark_competition = benchmark.get("competition") if isinstance(benchmark, dict) else None
    if isinstance(benchmark, dict) and isinstance(benchmark.get("problem_types"), dict):
        benchmark = benchmark["problem_types"].get(problem_type or "", None)
        if isinstance(benchmark, dict) and not benchmark.get("competition") and benchmark_competition:
            benchmark = {**benchmark, "competition": benchmark_competition}
    benchmark_result = None
    if isinstance(benchmark, dict):
        body_pages = profile.get("segments", {}).get("body_pages")
        summary = benchmark.get("summary", {})
        body_summary = summary.get("body_pages") or {}
        figure_summary = summary.get("figures_per_10_body_pages") or {}
        reference_p25 = body_summary.get("p25")
        cap_maturity_floor = round(0.9 * supplied_body_cap, 3) if supplied_body_cap else None
        if reference_p25 is None:
            maturity_floor = cap_maturity_floor
            maturity_source = "supplied_cap_90_percent" if cap_maturity_floor is not None else None
        elif cap_maturity_floor is None:
            maturity_floor = reference_p25
            maturity_source = "same_type_p25"
        elif cap_maturity_floor < reference_p25:
            maturity_floor = cap_maturity_floor
            maturity_source = "supplied_cap_90_percent"
        else:
            maturity_floor = reference_p25
            maturity_source = "same_type_p25"
        benchmark_result = {
            "competition": benchmark.get("competition"),
            "problem_type": benchmark.get("problem_type"),
            "body_pages": body_pages,
            "body_pages_reference": body_summary,
            "supplied_body_cap": supplied_body_cap,
            "maturity_floor": maturity_floor,
            "maturity_floor_source": maturity_source,
            "figures_per_10_body_pages": profile.get("figures", {}).get("per_10_body_pages"),
            "figure_density_reference": figure_summary,
            "layout_use": benchmark.get("layout_use", "forbidden"),
            "learning_scope": benchmark.get("learning_scope", []),
        }
        if body_pages and maturity_floor is not None and body_pages < maturity_floor:
            warnings.append(
                "body evidence segment is shorter than the applicable maturity floor "
                f"({body_pages} < {maturity_floor:g}, source={maturity_source}); "
                "inspect argument density before submission"
            )
        density = profile.get("figures", {}).get("per_10_body_pages")
        if density is not None and figure_summary.get("p25") is not None and density < figure_summary["p25"]:
            warnings.append(
                "figure evidence density is below the sampled lower-quartile range; this is a maturity warning, not a formatting violation"
            )

    if missing_roles:
        recommendations.append("Add the missing argument roles or merge them where the existing argument already answers the role.")
    if not profile.get("question_coverage"):
        recommendations.append("Explicitly map every subquestion to a section, result, and validation artifact.")
    recommendations.append("Write each figure/table into the argument before reporting its values; state comparison, mechanism, consequence, and boundary.")
    score = max(0, 100 - 18 * len(critical) - 5 * len(missing_roles) - 2 * len(warnings))
    return {
        "schema_version": 1,
        "generated_at": utc_now(),
        "problem_type": problem_type,
        "score": score,
        "band": "needs_revision" if critical else "developing" if warnings else "strong",
        "critical": critical,
        "warnings": warnings,
        "missing_roles": missing_roles,
        "benchmark": benchmark_result,
        "recommendations": recommendations,
        "rule_checks": rule_checks,
        "rule_boundary": (
            "Only the supplied competition rules and user-confirmed format authority are binding; "
            "benchmark profiles are competition-isolated audit metadata, and layout use is forbidden."
        ),
    }


def plan_markdown(problem_type: str, question_count: int, catalog_path: Path, requirements_path: Path | None) -> str:
    catalog = load_json(catalog_path, {})
    archetype = (catalog.get("archetypes") or {}).get(problem_type)
    if not isinstance(archetype, dict):
        raise ValueError(f"unknown problem type: {problem_type}")
    requirements = load_json(requirements_path, {}) if requirements_path else {}
    lines = [
        "# Paper Structure Plan",
        "",
        "## Authority and Constraints",
        "",
        "- User-supplied official rules/template override every line below.",
        f"- Problem type: `{problem_type}`.",
        "- Benchmark-derived structure is observational, not a formatting mandate.",
    ]
    if requirements:
        lines.append(f"- Parsed requirement record: `{requirements_path}`.")
        unresolved = requirements.get("unresolved") or []
        if unresolved:
            lines.append("- Unresolved rules: " + "; ".join(str(item) for item in unresolved[:5]))
    else:
        lines.append("- Parsed official requirement record: unresolved until `requirements_parser.py` is run.")

    lines.extend(["", "## Argument Roles", "", "| Role | Required claim or decision | Evidence artifact |", "|---|---|---|"])
    for role in archetype.get("required_roles", []):
        evidence = "; ".join(archetype.get("recommended_evidence", [])[:3])
        lines.append(f"| {ROLE_LABELS.get(role, role)} | To be completed from the current problem | {evidence or 'To be completed'} |")

    lines.extend(["", "## Question-to-Argument Map", "", "| Question | Decision or criterion | Model increment | Validation | Figure/table |", "|---|---|---|---|---|"])
    for index in range(1, question_count + 1):
        lines.append(f"| Q{index} |  |  |  |  |")

    lines.extend(["", "## Visual Evidence Plan", "", "| Visual | Argument role | Chart type | Claim it supports | Comparison encoded | Source data |", "|---|---|---|---|---|---|"])
    for item in archetype.get("recommended_evidence", []):
        lines.append(f"| {item} |  |  |  |  |  |")

    lines.extend(["", "## Common Failure Controls", ""])
    for item in archetype.get("common_failures", []):
        lines.append(f"- {item}")
    lines.extend(["", "## Planning Questions", ""])
    for item in archetype.get("planning_questions", []):
        lines.append(f"- {item}")
    lines.extend(["", "## Deviations", "", "- Deviation:", "- Reason:", "- Effect on reader navigation:", ""])
    return "\n".join(lines)


def _markdown_report(profile: dict[str, Any], audit: dict[str, Any]) -> str:
    segments = profile.get("segments", {})
    lines = [
        "# Manuscript Structure Audit",
        "",
        f"- Label: `{profile.get('label')}`",
        f"- Problem type: `{audit.get('problem_type')}`",
        f"- Diagnostic score: **{audit.get('score')} / 100** ({audit.get('band')})",
        f"- Total pages: **{profile.get('pages_total')}**",
        f"- Pages profiled: **{profile.get('pages_profiled')}**",
        f"- Body segment: **{segments.get('body_start')}–{segments.get('body_end')}** ({segments.get('body_pages')} pages)",
        f"- Figures / tables: **{profile.get('figures', {}).get('count')} / {profile.get('tables', {}).get('count')}**",
        f"- Figure density: **{profile.get('figures', {}).get('per_10_body_pages')} / 10 body pages**",
        "",
        "> This report separates official rules from corpus observations. Page and figure ranges do not become formatting rules.",
        "",
        "## Sections",
        "",
        "| Page | Role | Heading | Figures | Tables |",
        "|---:|---|---|---|---|",
    ]
    for item in profile.get("sections", []):
        lines.append(
            f"| {item.get('page')} | {item.get('role')} | {item.get('heading')} | "
            f"{', '.join(item.get('figures', []))} | {', '.join(item.get('tables', []))} |"
        )
    if audit.get("rule_checks"):
        lines.extend(["", "## Supplied Rule Checks", "", "| Rule | Scope | Limit | Observed | Status | Source class |", "|---|---|---:|---:|---|---|"])
        for check in audit["rule_checks"]:
            lines.append(
                f"| {check.get('rule')} | {check.get('scope')} | {check.get('limit')} | "
                f"{check.get('observed_pages')} | {check.get('status')} | {check.get('source_class')} |"
            )
    lines.extend(["", "## Findings", ""])
    for item in audit.get("critical", []):
        lines.append(f"- CRITICAL: {item}")
    for item in audit.get("warnings", []):
        lines.append(f"- WARN: {item}")
    for item in audit.get("recommendations", []):
        lines.append(f"- ACTION: {item}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    profile_parser = subparsers.add_parser("profile", help="profile one PDF, OCR JSON, Markdown, or TeX source")
    profile_parser.add_argument("--input", required=True, type=Path)
    profile_parser.add_argument("--page-map", type=Path)
    profile_parser.add_argument("--label")
    profile_parser.add_argument("--out", required=True, type=Path)
    profile_parser.add_argument("--report", type=Path)

    aggregate_parser = subparsers.add_parser("aggregate", help="aggregate profiles into a problem-type benchmark")
    aggregate_parser.add_argument("--profiles", nargs="+", required=True, type=Path)
    aggregate_parser.add_argument("--problem-type", required=True)
    aggregate_parser.add_argument("--out", required=True, type=Path)

    plan_parser = subparsers.add_parser("plan", help="generate an argument-role structure plan")
    plan_parser.add_argument("--problem-type", required=True)
    plan_parser.add_argument("--question-count", type=int, default=4)
    plan_parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    plan_parser.add_argument("--requirements", type=Path)
    plan_parser.add_argument("--out", required=True, type=Path)

    audit_parser = subparsers.add_parser("audit", help="profile and audit a manuscript structure")
    audit_parser.add_argument("--input", required=True, type=Path)
    audit_parser.add_argument("--page-map", type=Path)
    audit_parser.add_argument("--problem-type", required=True)
    audit_parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    audit_parser.add_argument("--benchmark", type=Path)
    audit_parser.add_argument("--requirements", type=Path)
    audit_parser.add_argument("--out", required=True, type=Path)
    audit_parser.add_argument("--report", type=Path)
    audit_parser.add_argument("--strict", action="store_true")

    args = parser.parse_args()
    if args.command == "aggregate":
        result = aggregate_profiles(args.profiles, args.problem_type)
        write_json_atomic(args.out.resolve(), result)
        print(f"paper_structure aggregate: {args.problem_type} ({len(result['sources'])} profiles)")
        print(f"  report: {args.out.resolve()}")
        return 0
    if args.command == "plan":
        markdown = plan_markdown(args.problem_type, args.question_count, args.catalog.resolve(), args.requirements.resolve() if args.requirements else None)
        output = args.out.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown, encoding="utf-8", newline="\n")
        print(f"paper_structure plan: {output}")
        return 0
    if args.command == "profile":
        profile = profile_paper(args.input, args.page_map, args.label)
        write_json_atomic(args.out.resolve(), profile)
        report = args.report or args.out.with_suffix(".md")
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(_markdown_report(profile, audit_profile(profile)), encoding="utf-8", newline="\n")
        print(f"paper_structure profile: {args.out.resolve()}")
        return 0

    profile = profile_paper(args.input, args.page_map)
    audit = audit_profile(
        profile,
        args.problem_type,
        args.catalog.resolve(),
        args.benchmark.resolve() if args.benchmark else None,
        args.requirements.resolve() if args.requirements else None,
    )
    result = {"schema_version": 1, "generated_at": utc_now(), "profile": profile, "audit": audit}
    write_json_atomic(args.out.resolve(), result)
    report = args.report or args.out.with_suffix(".md")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(_markdown_report(profile, audit), encoding="utf-8", newline="\n")
    passed = not audit["critical"]
    print(f"paper_structure: {'PASS' if passed else 'FAIL'} ({audit['score']} / 100)")
    for item in audit["critical"]:
        print(f"  FAIL: {item}")
    for item in audit["warnings"]:
        print(f"  WARN: {item}")
    print(f"  report: {report.resolve()}")
    return 0 if passed or not args.strict else 1


if __name__ == "__main__":
    raise SystemExit(main())

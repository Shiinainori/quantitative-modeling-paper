#!/usr/bin/env python3
"""Screen a manuscript against a local reference corpus with an explicit threshold."""

from __future__ import annotations

import argparse
import html
import re
import sys
import unicodedata
import zipfile
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree

from common import read_text, sha256_file, utc_now, write_json_atomic


SUPPORTED_SUFFIXES = {".txt", ".md", ".markdown", ".tex", ".latex", ".pdf", ".docx", ".html", ".htm"}
REFERENCE_STEMS = {
    "reference",
    "references",
    "bibliography",
    "refs",
    "appendix",
    "appendices",
    "参考文献",
    "附录",
}
REFERENCE_HEADING_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:\\?(?:section|chapter|part)\*?\s*\{)?\s*"
    r"(?:\d+(?:\.\d+)*\s+)?(?:references?|bibliography|参考文献|参考资料|"
    r"appendix|appendices|supplementary\s+material|附录|补充材料)\s*\}?\s*:?\s*$",
    re.IGNORECASE,
)
APPENDIX_HEADING_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:\\?(?:section|chapter|part)\*?\s*\{)?\s*"
    r"(?:\d+(?:\.\d+)*\s+|(?:[A-Z]\.?)\s+)?"
    r"(?:appendix|appendices|supplementary\s+material|附录|补充材料)\s*\}?\s*:?\s*$",
    re.IGNORECASE,
)
ANY_HEADING_RE = re.compile(r"^\s*(?:#{1,6}\s+|\\?(?:section|chapter|part)\*?\s*\{)")
INPUT_RE = re.compile(r"\\(?:input|include)\s*\{([^{}]+)\}")
TEX_HEADING_RE = re.compile(r"\\(?:section|chapter|part)\*?\s*\{([^{}]*)\}")
NORMALIZE_RE = re.compile(r"[^0-9a-z\u3400-\u4dbf\u4e00-\u9fff]+", re.IGNORECASE)


class ScreeningError(RuntimeError):
    """Raised when a required local input cannot be screened."""


@dataclass(frozen=True)
class TextUnit:
    locator: str
    text: str
    normalized: str
    shingles: frozenset[str]


@dataclass(frozen=True)
class SourceUnit:
    source_id: str
    source_path: str
    locator: str
    normalized: str
    shingles: frozenset[str]


class _HTMLText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def text(self) -> str:
        return "".join(self.parts)


def normalize_match_text(text: str) -> str:
    value = unicodedata.normalize("NFKC", text or "").lower()
    return NORMALIZE_RE.sub("", value)


def make_shingles(normalized: str, size: int) -> frozenset[str]:
    if size < 4:
        raise ValueError("ngram size must be at least 4")
    if len(normalized) < size:
        return frozenset()
    return frozenset(normalized[index:index + size] for index in range(len(normalized) - size + 1))


def _relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _discover_files(path: Path, *, candidate: bool) -> list[Path]:
    if not path.exists():
        raise ScreeningError(f"input path does not exist: {path}")
    if path.is_file():
        if path.suffix.lower() not in SUPPORTED_SUFFIXES:
            raise ScreeningError(f"unsupported input format: {path.suffix or '<none>'}")
        return [path.resolve()]
    if not path.is_dir():
        raise ScreeningError(f"input path is neither a file nor a directory: {path}")
    files = sorted(
        item.resolve()
        for item in path.rglob("*")
        if item.is_file() and item.suffix.lower() in SUPPORTED_SUFFIXES
    )
    if candidate:
        mains = [item for item in files if item.name.lower() == "main.tex"]
        if mains:
            return mains[:1]
    return files


def _tex_segment(path: Path, root: Path, stack: tuple[Path, ...]) -> str:
    resolved = path.resolve()
    if resolved in stack:
        raise ScreeningError(f"recursive TeX include: {resolved}")
    text = read_text(resolved)

    def replace(match: re.Match[str]) -> str:
        raw = match.group(1).strip()
        child = (resolved.parent / raw).with_suffix(".tex")
        if not child.is_file():
            child = resolved.parent / raw
        if not child.is_file():
            raise ScreeningError(f"TeX include not found from {resolved}: {raw}")
        return f"\n[[SOURCE:{_relative(child, root)}]]\n" + _tex_segment(child, root, stack + (resolved,)) + "\n"

    return INPUT_RE.sub(replace, text)


def _strip_tex_comments(text: str) -> str:
    lines = []
    for line in text.splitlines():
        escaped = False
        output = []
        for char in line:
            if char == "%" and not escaped:
                break
            output.append(char)
            escaped = char == "\\" and not escaped
            if char != "\\":
                escaped = False
        lines.append("".join(output))
    return "\n".join(lines)


def _mark_excluded_sections(
    text: str,
    *,
    include_references: bool,
    include_appendix: bool,
) -> tuple[str, dict[str, int]]:
    excluded = {"references_chars": 0, "appendix_chars": 0}
    lines = text.splitlines(keepends=True)
    active_exclusion: str | None = None
    tex_appendix_active = False
    output: list[str] = []
    for line in lines:
        stripped = line.strip()
        lowered = stripped.lower()
        if lowered == "\\appendix":
            tex_appendix_active = not include_appendix
            active_exclusion = "appendix_chars" if tex_appendix_active else None
            output.append("\n" if line.endswith("\n") else "")
            continue
        if lowered == "\\begin{appendices}":
            tex_appendix_active = not include_appendix
            active_exclusion = "appendix_chars" if tex_appendix_active else None
            output.append("\n" if line.endswith("\n") else "")
            continue
        if lowered == "\\end{appendices}":
            tex_appendix_active = False
            active_exclusion = None
            output.append("\n" if line.endswith("\n") else "")
            continue
        heading_text = stripped
        heading_match = TEX_HEADING_RE.search(stripped)
        if heading_match:
            heading_text = heading_match.group(1)
        if APPENDIX_HEADING_RE.match(heading_text):
            active_exclusion = None if include_appendix else "appendix_chars"
        elif REFERENCE_HEADING_RE.match(heading_text):
            active_exclusion = None if include_references else "references_chars"
        elif not tex_appendix_active and (
            ANY_HEADING_RE.match(stripped) or re.match(r"^\s*#{1,6}\s+", stripped)
        ):
            active_exclusion = None
        if active_exclusion:
            excluded[active_exclusion] += len(stripped)
            output.append("\n" if line.endswith("\n") else "")
        else:
            output.append(line)
    return "".join(output), excluded


def _plain_tex(text: str) -> str:
    value = _strip_tex_comments(text)
    value = re.sub(r"\\begin\{(?:thebibliography|appendices)\}.*?\\end\{(?:thebibliography|appendices)\}", " ", value, flags=re.S)
    value = re.sub(r"\\bibliography\s*\{[^{}]*\}", " ", value)
    value = re.sub(r"\\bibliographystyle\s*\{[^{}]*\}", " ", value)
    value = re.sub(r"\\(?:cite[A-Za-z]*|ref|eqref|label|index|footnote)\*?\s*(?:\[[^\]]*\]){0,2}\s*\{[^{}]*\}", " ", value)
    value = re.sub(r"\\(?:begin|end)\s*\{[^{}]*\}", " ", value)
    value = TEX_HEADING_RE.sub(r"\n\1\n", value)
    value = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", value)
    value = value.replace("~", " ").replace("\\\\", "\n")
    value = value.replace("{", " ").replace("}", " ")
    return value


def _split_units(text: str, locator_base: str, *, max_chars: int = 1200) -> list[tuple[str, str]]:
    lines = text.splitlines()
    units: list[tuple[str, str]] = []
    buffer: list[str] = []
    start_line = 1
    for line_number, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            if buffer:
                units.append((f"{locator_base}:L{start_line}-L{line_number - 1}", " ".join(buffer)))
                buffer = []
            continue
        if not buffer:
            start_line = line_number
        buffer.append(stripped)
        if len(" ".join(buffer)) >= max_chars:
            units.append((f"{locator_base}:L{start_line}-L{line_number}", " ".join(buffer)))
            buffer = []
    if buffer:
        units.append((f"{locator_base}:L{start_line}-L{len(lines)}", " ".join(buffer)))
    return units


def _split_marked_units(
    text: str,
    marker: str,
    default_locator: str,
    *,
    max_chars: int = 1200,
) -> list[tuple[str, str]]:
    pattern = re.compile(rf"^\[\[{re.escape(marker)}:([^\]]+)\]\]\s*$")
    units: list[tuple[str, str]] = []
    current_locator = default_locator
    buffer: list[str] = []

    def flush() -> None:
        if buffer:
            units.extend(_split_units("\n".join(buffer), current_locator, max_chars=max_chars))
            buffer.clear()

    for line in text.splitlines():
        match = pattern.match(line.strip())
        if match:
            flush()
            current_locator = match.group(1).strip()
        else:
            buffer.append(line)
    flush()
    return units


def _pdf_text(path: Path) -> str:
    try:
        import pypdfium2 as pdfium  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ScreeningError(
            f"PDF input requires pypdfium2 in the active Python environment: {path}"
        ) from exc
    pages: list[str] = []
    document = pdfium.PdfDocument(str(path))
    try:
        for index, page in enumerate(document, start=1):
            page_text = page.get_textpage().get_text_range()
            pages.append(f"[[PAGE:p{index:04d}]]\n{page_text}")
    finally:
        document.close()
    return "\n".join(pages)


def _docx_text(path: Path) -> str:
    try:
        with zipfile.ZipFile(path) as archive:
            raw = archive.read("word/document.xml")
    except (KeyError, zipfile.BadZipFile) as exc:
        raise ScreeningError(f"invalid DOCX document: {path}") from exc
    root = ElementTree.fromstring(raw)
    namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paragraphs: list[str] = []
    for index, paragraph in enumerate(root.findall(".//w:p", namespace), start=1):
        text = "".join(node.text or "" for node in paragraph.findall(".//w:t", namespace)).strip()
        if text:
            paragraphs.append(f"[[PARA:p{index:04d}]]\n{text}")
    return "\n".join(paragraphs)


def _html_text(path: Path) -> str:
    parser = _HTMLText()
    parser.feed(read_text(path))
    return html.unescape(parser.text())


def _load_units(
    path: Path,
    root: Path,
    *,
    include_references: bool,
    include_appendix: bool,
) -> tuple[list[tuple[str, str]], dict[str, int]]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text = _pdf_text(path)
        text, excluded = _mark_excluded_sections(
            text,
            include_references=include_references,
            include_appendix=include_appendix,
        )
        return _split_marked_units(text, "PAGE", "pdf", max_chars=1600), excluded
    if suffix == ".docx":
        text = _docx_text(path)
        text, excluded = _mark_excluded_sections(
            text,
            include_references=include_references,
            include_appendix=include_appendix,
        )
        return _split_marked_units(text, "PARA", "docx"), excluded
    if suffix in {".html", ".htm"}:
        text = _html_text(path)
    elif suffix in {".tex", ".latex"}:
        text = _tex_segment(path, root, ())
    else:
        text = read_text(path)
    text, excluded = _mark_excluded_sections(
        text,
        include_references=include_references,
        include_appendix=include_appendix,
    )
    if suffix in {".tex", ".latex"}:
        text = _plain_tex(text)
    if suffix in {".tex", ".latex"}:
        return _split_marked_units(text, "SOURCE", _relative(path, root)), excluded
    return _split_units(text, _relative(path, root)), excluded


def _collect_candidate(
    candidate: Path,
    *,
    include_references: bool,
    include_appendix: bool,
    ngram_size: int,
) -> tuple[list[TextUnit], dict[str, int], list[dict[str, str]]]:
    root = candidate if candidate.is_dir() else candidate.parent
    files = _discover_files(candidate, candidate=True)
    units: list[TextUnit] = []
    excluded = {"references_chars": 0, "appendix_chars": 0}
    inventory: list[dict[str, str]] = []
    for path in files:
        if not include_references and path.stem.lower() in REFERENCE_STEMS:
            excluded["references_chars"] += path.stat().st_size
            continue
        if not include_appendix and path.stem.lower() in {"appendix", "appendices", "附录"}:
            excluded["appendix_chars"] += path.stat().st_size
            continue
        raw_units, file_excluded = _load_units(
            path,
            root,
            include_references=include_references,
            include_appendix=include_appendix,
        )
        for key, value in file_excluded.items():
            excluded[key] += value
        screenable_units = 0
        for locator, text in raw_units:
            normalized = normalize_match_text(text)
            shingles = make_shingles(normalized, ngram_size)
            if shingles:
                units.append(TextUnit(locator=locator, text=text, normalized=normalized, shingles=shingles))
                screenable_units += 1
        inventory.append(
            {
                "path": _relative(path, root),
                "sha256": sha256_file(path),
                "bytes": str(path.stat().st_size),
                "screenable_units": str(screenable_units),
            }
        )
    if not units:
        raise ScreeningError("candidate contains no screenable text after exclusions")
    return units, excluded, inventory


def _collect_references(
    references: Path,
    candidate_paths: set[Path],
    *,
    ngram_size: int,
) -> tuple[list[SourceUnit], list[dict[str, str]]]:
    root = references if references.is_dir() else references.parent
    files = [
        path
        for path in _discover_files(references, candidate=False)
        if path.resolve() not in candidate_paths
    ]
    sources: list[SourceUnit] = []
    inventory: list[dict[str, str]] = []
    for path in files:
        raw_units, _ = _load_units(
            path,
            root,
            include_references=True,
            include_appendix=True,
        )
        source_id = _relative(path, root)
        screenable_units = 0
        for locator, text in raw_units:
            normalized = normalize_match_text(text)
            shingles = make_shingles(normalized, ngram_size)
            if shingles:
                sources.append(
                    SourceUnit(
                        source_id=source_id,
                        source_path=_relative(path, root),
                        locator=locator,
                        normalized=normalized,
                        shingles=shingles,
                    )
                )
                screenable_units += 1
        inventory.append(
            {
                "source_id": source_id,
                "path": source_id,
                "sha256": sha256_file(path),
                "bytes": str(path.stat().st_size),
                "screenable_units": str(screenable_units),
            }
        )
    if not sources:
        raise ScreeningError("reference corpus contains no screenable text")
    return sources, inventory


def _duplicate_units(units: Iterable[TextUnit]) -> tuple[float, list[dict[str, str]]]:
    groups: dict[str, list[TextUnit]] = {}
    for unit in units:
        if len(unit.normalized) < 80:
            continue
        groups.setdefault(unit.normalized, []).append(unit)
    duplicated_chars = 0
    total_chars = sum(len(unit.normalized) for unit in units)
    findings: list[dict[str, str]] = []
    for repeated in groups.values():
        if len(repeated) < 2:
            continue
        duplicated_chars += sum(len(unit.normalized) for unit in repeated[1:])
        findings.append(
            {
                "first_locator": repeated[0].locator,
                "duplicate_locator": repeated[1].locator,
                "excerpt": repeated[0].normalized[:120],
                "normalized_chars": str(len(repeated[0].normalized)),
            }
        )
    percent = round(100.0 * duplicated_chars / total_chars, 2) if total_chars else 0.0
    return percent, findings


def screen(
    *,
    candidate: Path,
    references: Path,
    threshold_percent: float,
    report_path: Path,
    include_references: bool = False,
    include_appendix: bool = False,
    ngram_size: int = 12,
    max_snippets: int = 20,
) -> dict[str, object]:
    if not 0.0 <= threshold_percent <= 100.0:
        raise ScreeningError("threshold-percent must be between 0 and 100")
    if ngram_size < 4:
        raise ScreeningError("ngram-size must be at least 4")
    candidate = candidate.resolve()
    references = references.resolve()
    candidate_files = set(_discover_files(candidate, candidate=True))
    units, excluded, candidate_inventory = _collect_candidate(
        candidate,
        include_references=include_references,
        include_appendix=include_appendix,
        ngram_size=ngram_size,
    )
    sources, reference_inventory = _collect_references(
        references,
        candidate_files,
        ngram_size=ngram_size,
    )

    source_index: dict[str, set[str]] = {}
    first_source_locator: dict[tuple[str, str], tuple[str, str]] = {}
    for source in sources:
        for shingle in source.shingles:
            source_index.setdefault(shingle, set()).add(source.source_id)
            first_source_locator.setdefault((shingle, source.source_id), (source.locator, source.source_id))

    candidate_shingles: set[str] = set()
    for unit in units:
        candidate_shingles.update(unit.shingles)
    matched_shingles = candidate_shingles & set(source_index)
    external = round(100.0 * len(matched_shingles) / len(candidate_shingles), 2) if candidate_shingles else 0.0

    source_counts: dict[str, int] = {}
    for shingle in matched_shingles:
        for source_id in source_index[shingle]:
            source_counts[source_id] = source_counts.get(source_id, 0) + 1
    source_metrics = [
        {
            "source_id": source_id,
            "matched_shingles": count,
            "candidate_similarity_percent": round(100.0 * count / len(candidate_shingles), 2),
        }
        for source_id, count in sorted(source_counts.items(), key=lambda item: (-item[1], item[0]))
    ]
    max_source = source_metrics[0]["candidate_similarity_percent"] if source_metrics else 0.0

    snippets: list[dict[str, str]] = []
    seen_pairs: set[tuple[str, str]] = set()
    for unit in units:
        for shingle in sorted(unit.shingles):
            owners = sorted(source_index.get(shingle, set()))
            for source_id in owners:
                pair = (unit.locator, source_id)
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)
                start = unit.normalized.find(shingle)
                source_locator, _ = first_source_locator[(shingle, source_id)]
                snippets.append(
                    {
                        "candidate_locator": unit.locator,
                        "source_id": source_id,
                        "source_locator": source_locator,
                        "candidate_excerpt": unit.normalized[max(0, start):start + 120],
                    }
                )
                break
            if len(snippets) >= max_snippets:
                break
        if len(snippets) >= max_snippets:
            break

    internal_percent, duplicates = _duplicate_units(units)
    threshold_failures = []
    if external > threshold_percent:
        threshold_failures.append("external_similarity_percent exceeds user threshold")
    if max_source > threshold_percent:
        threshold_failures.append("max_source_similarity_percent exceeds user threshold")
    warnings: list[str] = []
    unreadable_reference_files = [
        str(row.get("source_id", row.get("path", "")))
        for row in reference_inventory
        if str(row.get("screenable_units", "0")) == "0"
    ]
    if internal_percent > 0:
        warnings.append("internal duplication detected; it is reported separately and is not covered by the user threshold")
    if unreadable_reference_files:
        warnings.append(
            f"{len(unreadable_reference_files)} local reference file(s) had no screenable text; OCR or convert them before relying on corpus coverage"
        )
    if external > 0:
        warnings.append("lexical overlap cannot distinguish quotation, common technical phrasing, paraphrase, translation, or idea reuse")
    warnings.append("this is a local text-similarity screening, not an official CNKI, Turnitin, PaperPass, or competition result")

    report: dict[str, object] = {
        "schema_version": 1,
        "kind": "local_text_similarity_screening",
        "local_only": True,
        "network_access": False,
        "external_service_called": False,
        "generated_at": utc_now(),
        "passed": not threshold_failures,
        "threshold_percent": threshold_percent,
        "threshold_source": "user_specified",
        "threshold_explicit": True,
        "candidate": str(candidate),
        "reference_corpus": str(references),
        "metrics": {
            "external_similarity_percent": external,
            "max_source_similarity_percent": max_source,
            "internal_duplication_percent": internal_percent,
        },
        "threshold_failures": threshold_failures,
        "warnings": warnings,
        "method": {
            "name": "normalized_character_ngram_overlap",
            "ngram_size": ngram_size,
            "unique_candidate_shingles": len(candidate_shingles),
            "matched_candidate_shingles": len(matched_shingles),
        },
        "scope": {
            "references_included": include_references,
            "appendix_included": include_appendix,
            "excluded_char_counts": excluded,
        },
        "candidate_inventory": candidate_inventory,
        "reference_inventory": reference_inventory,
        "unreadable_reference_files": unreadable_reference_files,
        "source_metrics": source_metrics,
        "matched_snippets": snippets,
        "internal_duplicates": duplicates[:max_snippets],
        "limitations": [
            "Only locally supplied reference files are searched.",
            "No network request is made and no external plagiarism service is called.",
            "Exact character n-gram overlap is weak against paraphrase, translation, and idea reuse.",
            "The internal-duplication metric identifies repeated normalized units and is advisory only.",
            "Files with no readable text, such as scanned PDFs without OCR, are listed separately and are not silently counted as covered.",
            "The report cannot substitute for a licensed or institution-approved plagiarism service.",
        ],
    }
    write_json_atomic(report_path.resolve(), report)
    return report


def percentage(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("threshold must be a number between 0 and 100") from exc
    if not 0.0 <= parsed <= 100.0:
        raise argparse.ArgumentTypeError("threshold must be between 0 and 100")
    return parsed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path, help="manuscript PDF, source file, or source directory")
    parser.add_argument("--references", required=True, type=Path, help="local corpus file or directory")
    parser.add_argument("--threshold-percent", required=True, type=percentage, help="user-specified maximum external similarity percentage")
    parser.add_argument("--report", required=True, type=Path, help="JSON audit output")
    parser.add_argument("--include-references", action="store_true")
    parser.add_argument("--include-appendix", action="store_true")
    parser.add_argument("--ngram-size", type=int, default=12)
    parser.add_argument("--max-snippets", type=int, default=20)
    args = parser.parse_args()

    try:
        report = screen(
            candidate=args.candidate,
            references=args.references,
            threshold_percent=args.threshold_percent,
            report_path=args.report,
            include_references=args.include_references,
            include_appendix=args.include_appendix,
            ngram_size=args.ngram_size,
            max_snippets=max(1, args.max_snippets),
        )
    except ScreeningError as exc:
        print(f"plagiarism_check: ERROR: {exc}", file=sys.stderr)
        return 2

    metrics = report["metrics"]
    assert isinstance(metrics, dict)
    print(
        f"plagiarism_check: {'PASS' if report['passed'] else 'FAIL'} "
        f"external={metrics['external_similarity_percent']:.2f}% "
        f"max_source={metrics['max_source_similarity_percent']:.2f}% "
        f"internal={metrics['internal_duplication_percent']:.2f}% "
        f"threshold={args.threshold_percent:.2f}%"
    )
    print(f"  report: {args.report.resolve()}")
    for problem in report["threshold_failures"]:
        print(f"  FAIL: {problem}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Gate the abstract page typography: title present, abstract size matches body.

Text checks cannot see a missing title or an abstract set smaller than the body.
This tool reads per-character font sizes from the compiled PDF with pypdfium2
and blocks two defects:

- a missing title: no text run clearly larger than the body appears above the
  abstract heading on the abstract page;
- an abstract font size that differs from the body font size (for example an
  abstract set in 10.5pt while the body is 12pt).

Reading needs `pypdfium2`. Without it the audit reports `unavailable` instead of
inventing a verdict.
"""

from __future__ import annotations

import argparse
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from common import utc_now, write_json_atomic


MIN_FONT_SIZE = 1.5
TITLE_MIN_CHARS = 4
APPENDIX_HEADING_RE = re.compile(
    r"^(?:[一二三四五六七八九十]+、)?\s*(?:附\s*录|Appendix)\s*[A-Z0-9一二三四五六七八九十]*$",
    re.IGNORECASE,
)


@dataclass
class Thresholds:
    """Font-size gates. Sizes are PDF points; ratios are relative to the body."""

    title_ratio: float = 1.20
    abstract_tolerance: float = 0.08
    abstract_page: int = 1
    body_start: int | None = None
    body_end: int | None = None


def _pdfium() -> Any:
    try:
        import pypdfium2
    except Exception:  # pragma: no cover - depends on the host environment
        return None
    return pypdfium2


def _mode(values: list[float]) -> float | None:
    if not values:
        return None
    counts = Counter(values)
    return max(counts.items(), key=lambda item: (item[1], item[0]))[0]


def _page_chars(page: Any) -> list[tuple[str, float, float]]:
    """Return (character, font size, top coordinate) for visible characters."""

    try:
        textpage = page.get_textpage()
    except Exception:
        return []
    try:
        count = textpage.count_chars()
    except Exception:
        return []
    try:
        from pypdfium2 import raw
    except Exception:
        return []
    out: list[tuple[str, float, float]] = []
    for index in range(count):
        try:
            size = float(raw.FPDFText_GetFontSize(textpage.raw, index))
        except Exception:
            continue
        if size < MIN_FONT_SIZE:
            continue
        try:
            char = textpage.get_text_range(index, 1)
        except Exception:
            char = ""
        try:
            top = float(textpage.get_charbox(index)[3])
        except Exception:
            top = 0.0
        out.append((char, round(size, 1), top))
    return out


def _heading_top(chars: list[tuple[str, float, float]]) -> float | None:
    text = "".join(char for char, _, _ in chars)
    lowered = text.lower()
    for index, (char, _, top) in enumerate(chars):
        if char == "摘" and index + 1 < len(chars) and chars[index + 1][0] == "要":
            return top
        if lowered.startswith("abstract", index):
            return top
    return None


def evaluate(
    abstract_chars: list[tuple[str, float, float]],
    body_sizes: list[float],
    page_height: float,
    limits: Thresholds,
) -> dict[str, Any]:
    """Pure decision function so the gate can be tested without a live PDF."""

    body_size = _mode(body_sizes)
    abstract_size = _mode([size for _, size, _ in abstract_chars])
    result: dict[str, Any] = {
        "body_size": body_size,
        "abstract_size": abstract_size,
        "abstract_ratio": None,
        "title_size": None,
        "title_chars": 0,
        "title_top_fraction": None,
        "title_present": False,
        "font_match": False,
        "errors": [],
    }
    if body_size is None or abstract_size is None:
        result["errors"].append("could not measure body or abstract font size from the PDF")
        return result
    ratio = abstract_size / body_size
    result["abstract_ratio"] = round(ratio, 3)
    result["font_match"] = abs(ratio - 1.0) <= limits.abstract_tolerance
    heading_top = _heading_top(abstract_chars)
    threshold = body_size * limits.title_ratio
    title_candidates = [
        (size, top)
        for _, size, top in abstract_chars
        if size >= threshold and (heading_top is None or top > heading_top)
    ]
    if title_candidates:
        result["title_size"] = max(size for size, _ in title_candidates)
        result["title_chars"] = len(title_candidates)
        if page_height:
            result["title_top_fraction"] = round(
                (page_height - max(top for _, top in title_candidates)) / page_height, 3
            )
    result["title_present"] = len(title_candidates) >= TITLE_MIN_CHARS
    if not result["title_present"]:
        result["errors"].append(
            f"missing title: no text run at least {limits.title_ratio:.2f}x the body "
            f"size ({body_size}pt) above the abstract heading"
        )
    if not result["font_match"]:
        result["errors"].append(
            f"abstract font size {abstract_size}pt differs from body {body_size}pt "
            f"(ratio {ratio:.2f}, tolerance +/-{limits.abstract_tolerance:.0%})"
        )
    return result


def _appendix_page(document: Any) -> int | None:
    for index in range(len(document)):
        page = document[index]
        try:
            text = page.get_textpage().get_text_range(0, 1800)
        except Exception:
            continue
        for line in text.splitlines()[:40]:
            stripped = "".join(line.split())
            if stripped and APPENDIX_HEADING_RE.match(stripped):
                return index + 1
    return None


def audit(
    root: Path,
    pdf: Path | None = None,
    *,
    strict: bool = False,
    limits: Thresholds | None = None,
    out: Path | None = None,
) -> dict[str, Any]:
    root = root.resolve()
    limits = limits or Thresholds()
    pdf_path = (pdf or root / "paper" / "main.pdf").resolve()
    report_path = out or root / "audit" / "TYPOGRAPHY.json"
    result: dict[str, Any] = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "root": str(root),
        "pdf": str(pdf_path),
        "strict": strict,
        "thresholds": asdict(limits),
        "status": "ok",
        "page_count": 0,
        "abstract_page": limits.abstract_page,
        "body": {"start": None, "end": None},
        "body_size": None,
        "abstract_size": None,
        "abstract_ratio": None,
        "title_size": None,
        "title_chars": 0,
        "title_top_fraction": None,
        "title_present": False,
        "font_match": False,
        "problems": [],
        "warnings": [],
        "passed": True,
    }
    if not pdf_path.is_file():
        result.update(status="missing_pdf", passed=False)
        result["problems"].append(f"PDF not found: {pdf_path}")
        write_json_atomic(report_path, result)
        return result
    pdfium = _pdfium()
    if pdfium is None:
        result.update(status="unavailable")
        result["warnings"].append("pypdfium2 is not installed; typography check was skipped")
        write_json_atomic(report_path, result)
        return result
    try:
        document = pdfium.PdfDocument(str(pdf_path))
    except Exception as error:
        result.update(status="unreadable")
        result["warnings"].append(f"could not open the PDF: {error}")
        write_json_atomic(report_path, result)
        return result
    try:
        page_count = len(document)
        result["page_count"] = page_count
        abstract_index = max(0, min(page_count - 1, limits.abstract_page - 1))
        abstract_page = document[abstract_index]
        page_height = float(abstract_page.get_size()[1])
        abstract_chars = _page_chars(abstract_page)
        appendix = _appendix_page(document)
        start = limits.body_start or (limits.abstract_page + 1)
        end = limits.body_end or (appendix - 1 if appendix else page_count)
        end = min(end, page_count)
        if start > end:
            start, end = limits.abstract_page, page_count
        body_sizes: list[float] = []
        for page_number in range(start, end + 1):
            body_sizes.extend(size for _, size, _ in _page_chars(document[page_number - 1]))
        result["body"] = {"start": start, "end": end}
        evaluation = evaluate(abstract_chars, body_sizes, page_height, limits)
        for key in (
            "body_size",
            "abstract_size",
            "abstract_ratio",
            "title_size",
            "title_chars",
            "title_top_fraction",
            "title_present",
            "font_match",
        ):
            result[key] = evaluation.get(key)
        result["problems"].extend(evaluation["errors"])
    finally:
        try:
            document.close()
        except Exception:
            pass
    if strict:
        result["problems"].extend(result["warnings"])
        result["warnings"] = []
    result["passed"] = not result["problems"]
    write_json_atomic(report_path, result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--pdf", type=Path, help="default: <root>/paper/main.pdf")
    parser.add_argument("--out", type=Path, help="default: <root>/audit/TYPOGRAPHY.json")
    parser.add_argument("--abstract-page", type=int, default=1)
    parser.add_argument("--body-start", type=int)
    parser.add_argument("--body-end", type=int)
    parser.add_argument("--title-ratio", type=float)
    parser.add_argument("--abstract-tolerance", type=float)
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    args = parser.parse_args()
    limits = Thresholds(abstract_page=args.abstract_page)
    if args.body_start is not None:
        limits.body_start = args.body_start
    if args.body_end is not None:
        limits.body_end = args.body_end
    if args.title_ratio is not None:
        limits.title_ratio = args.title_ratio
    if args.abstract_tolerance is not None:
        limits.abstract_tolerance = args.abstract_tolerance
    result = audit(args.root, args.pdf, strict=args.strict, limits=limits, out=args.out)
    if result["status"] in {"unavailable", "unreadable"}:
        label = "SKIP"
    else:
        label = "PASS" if result["passed"] else "FAIL"
    print(
        f"typography: {label} ({len(result['problems'])} problems / "
        f"{result['page_count']} pages, body {result['body_size']}pt, "
        f"abstract {result['abstract_size']}pt, title {result['title_size']}pt)"
    )
    for problem in result["problems"]:
        print(f"  FAIL: {problem}")
    for warning in result["warnings"]:
        print(f"  WARN: {warning}")
    print(f"  report: {args.out or args.root.resolve() / 'audit' / 'TYPOGRAPHY.json'}")
    if result["status"] in {"missing_pdf"}:
        return 1
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

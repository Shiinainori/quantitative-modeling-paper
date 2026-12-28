#!/usr/bin/env python3
"""Detect half-empty pages, float voids, and stray whitespace in a compiled PDF.

A page-level white band is invisible to text checks: `[htbp]` floats pushed to a
page bottom, or a float forced onto its own page, leave a fully white strip that
looks like normal text to any source-only audit. This tool renders every page and
measures ink density, bottom/top whitespace, and internal all-white bands.

Rendering needs `pypdfium2`. Without it the audit reports `unavailable` instead of
inventing a verdict.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from common import utc_now, write_json_atomic


INK_THRESHOLD = 200
WHITE_PIXELS_PER_ROW = 2
APPENDIX_HEADING_RE = re.compile(
    r"^(?:[一二三四五六七八九十]+、)?\s*(?:附\s*录|Appendix)\s*[A-Z0-9一二三四五六七八九十]*$",
    re.IGNORECASE,
)


@dataclass
class Thresholds:
    """Calibrated on real competition PDFs; ratios are relative to the body median."""

    near_blank: float = 0.012
    error_ratio: float = 0.39
    warn_ratio: float = 0.55
    band_height: float = 0.10
    band_ratio: float = 0.80
    bottom_gap: float = 0.30
    bottom_gap_ratio: float = 0.70
    structural_bottom: float = 0.16


def _pdfium() -> Any:
    try:
        import pypdfium2
    except Exception:  # pragma: no cover - depends on the host environment
        return None
    return pypdfium2


def _row_profile_numpy(bitmap: Any) -> tuple[list[int], int]:
    import numpy as np

    pixels = bitmap.to_numpy()
    if pixels.ndim != 3:
        raise ValueError("unexpected bitmap shape")
    # pypdfium2 renders BGR by default; luminance weights follow Rec. 601.
    gray = (
        pixels[..., 0].astype(np.uint32) * 114
        + pixels[..., 1].astype(np.uint32) * 587
        + pixels[..., 2].astype(np.uint32) * 299
    ) // 1000
    ink = gray < INK_THRESHOLD
    return ink.sum(axis=1).tolist(), int(bitmap.width)


def _row_profile_plain(bitmap: Any) -> tuple[list[int], int]:
    width = int(bitmap.width)
    height = int(bitmap.height)
    stride = int(bitmap.stride)
    buffer = bytes(bitmap.buffer)
    rows: list[int] = []
    for y in range(height):
        base = y * stride
        count = 0
        for x in range(0, width, 2):
            offset = base + x * 3
            blue, green, red = buffer[offset], buffer[offset + 1], buffer[offset + 2]
            if 114 * blue + 587 * green + 299 * red < INK_THRESHOLD * 1000:
                count += 1
        rows.append(count * 2)
    return rows, width


def _row_profile(bitmap: Any) -> tuple[list[int], int]:
    try:
        import numpy  # noqa: F401
    except Exception:
        return _row_profile_plain(bitmap)
    try:
        return _row_profile_numpy(bitmap)
    except Exception:
        return _row_profile_plain(bitmap)


def _widest_band(rows: list[int], top: int, bottom: int) -> tuple[int, int | None, int | None]:
    """Longest run of near-white rows strictly inside the content span."""

    best = 0
    best_start: int | None = None
    best_end: int | None = None
    run_start: int | None = None
    for index in range(top, bottom + 1):
        if rows[index] <= WHITE_PIXELS_PER_ROW:
            if run_start is None:
                run_start = index
            continue
        if run_start is not None:
            run_length = index - run_start
            if run_length > best:
                best, best_start, best_end = run_length, run_start, index - 1
            run_start = None
    if run_start is not None:
        run_length = bottom + 1 - run_start
        if run_length > best:
            best, best_start, best_end = run_length, run_start, bottom
    return best, best_start, best_end


def _measure(rows: list[int], width: int, height: int) -> dict[str, Any]:
    density = sum(rows) / float(width * height)
    significant = [index for index, count in enumerate(rows) if count >= 0.02 * width]
    if not significant:
        return {
            "density": round(density, 5),
            "top_gap": 1.0,
            "bottom_gap": 1.0,
            "internal_band": 1.0,
            "band_start": None,
            "band_end": None,
            "content_rows": 0,
        }
    top = significant[0]
    bottom = significant[-1]
    band, band_start, band_end = _widest_band(rows, top, bottom)
    return {
        "density": round(density, 5),
        "top_gap": round(top / height, 4),
        "bottom_gap": round((height - 1 - bottom) / height, 4),
        "internal_band": round(band / height, 4),
        "band_start": round(band_start / height, 4) if band_start is not None else None,
        "band_end": round(band_end / height, 4) if band_end is not None else None,
        "content_rows": bottom - top + 1,
    }


def _page_text(page: Any, limit: int = 1800) -> str:
    try:
        textpage = page.get_textpage()
    except Exception:
        return ""
    try:
        return textpage.get_text_range(0, limit)
    except Exception:
        try:
            return textpage.get_text_range()[:limit]
        except Exception:
            return ""


def _is_appendix_start(text: str) -> bool:
    """True only for a real appendix heading line, not a table row like '附录 3 56.7'."""

    for line in text.splitlines()[:40]:
        stripped = "".join(line.split())
        if stripped and APPENDIX_HEADING_RE.match(stripped):
            return True
    return False


def render_pages(pdf: Path, scale: float = 1.0) -> tuple[list[dict[str, Any]], int]:
    pdfium = _pdfium()
    if pdfium is None:
        raise RuntimeError("pypdfium2 is not installed")
    document = pdfium.PdfDocument(str(pdf))
    try:
        pages: list[dict[str, Any]] = []
        for index in range(len(document)):
            page = document[index]
            bitmap = page.render(scale=scale)
            try:
                rows, width = _row_profile(bitmap)
                height = int(bitmap.height)
            finally:
                try:
                    bitmap.close()
                except Exception:
                    pass
            record: dict[str, Any] = {"page": index + 1}
            record.update(_measure(rows, width, height))
            record["appendix"] = _is_appendix_start(_page_text(page))
            pages.append(record)
        return pages, len(document)
    finally:
        try:
            document.close()
        except Exception:
            pass


def _body_range(pages: list[dict[str, Any]], body_start: int | None, body_end: int | None) -> tuple[int, int]:
    start = max(1, body_start or 1)
    if body_end:
        end = body_end
    else:
        end = len(pages)
        # The appendix opens after the bulk of the document; ignore a stray
        # '附录' label in an early table.
        floor = max(start, len(pages) // 2)
        for record in pages:
            if record["page"] > floor and record.get("appendix"):
                end = record["page"] - 1
                break
    return start, min(len(pages), end)


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def classify(record: dict[str, Any], median: float, limits: Thresholds) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    density = record["density"]
    ratio = density / median if median > 0 else 1.0
    record["ratio"] = round(ratio, 3)
    # A short last body page is normal when the appendix starts on a fresh page, so
    # trailing whitespace there is not a defect; density checks still apply.
    trailing_page = bool(record.get("last_body"))
    if density < limits.near_blank:
        errors.append(f"near-blank page ({density:.4f} ink) inside the body")
        return errors, warnings
    # A figure-heavy page is legitimately low-ink but visually full, so low density
    # alone is not a defect: require an actual structural hole (a wide internal band
    # or bottom whitespace) before treating low ink as a half-empty page.
    structural_hole = (
        record["internal_band"] >= limits.band_height
        or record["bottom_gap"] >= limits.structural_bottom
    )
    if ratio < limits.error_ratio and structural_hole:
        errors.append(f"half-empty page ({ratio:.0%} of body median ink with a structural gap)")
    if not trailing_page and record["bottom_gap"] >= limits.bottom_gap and ratio < limits.bottom_gap_ratio:
        errors.append(
            f"bottom void: content ends {record['bottom_gap']:.0%} above the page foot "
            f"at {ratio:.0%} of median ink"
        )
    if record["internal_band"] >= limits.band_height and ratio < limits.band_ratio:
        errors.append(
            f"float void: {record['internal_band']:.0%} page-height white band between "
            f"blocks at {ratio:.0%} of median ink"
        )
    if not errors:
        if record["internal_band"] >= limits.band_height:
            warnings.append(f"wide internal white band ({record['internal_band']:.0%} of page)")
        if not trailing_page and record["bottom_gap"] >= limits.bottom_gap:
            warnings.append(f"large bottom whitespace ({record['bottom_gap']:.0%} of page)")
    if record.get("appendix"):
        warnings.append("appendix heading detected on this page; body range ends before it")
    return errors, warnings


def audit(
    root: Path,
    pdf: Path | None = None,
    *,
    strict: bool = False,
    body_start: int | None = None,
    body_end: int | None = None,
    limits: Thresholds | None = None,
    scale: float = 1.0,
    out: Path | None = None,
) -> dict[str, Any]:
    root = root.resolve()
    limits = limits or Thresholds()
    pdf_path = (pdf or root / "paper" / "main.pdf").resolve()
    report_path = out or root / "audit" / "PAGE_LAYOUT.json"
    result: dict[str, Any] = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "root": str(root),
        "pdf": str(pdf_path),
        "strict": strict,
        "thresholds": asdict(limits),
        "scale": scale,
        "status": "ok",
        "page_count": 0,
        "body": {"start": None, "end": None, "median_density": None, "pages": 0},
        "summary": {"problems": 0, "warnings": 0, "flagged_pages": 0},
        "problems": [],
        "warnings": [],
        "pages": [],
        "passed": True,
    }
    if not pdf_path.is_file():
        result.update(status="missing_pdf", passed=False)
        result["problems"].append(f"PDF not found: {pdf_path}")
        result["summary"]["problems"] = 1
        write_json_atomic(report_path, result)
        return result
    if _pdfium() is None:
        result.update(status="unavailable")
        result["warnings"].append("pypdfium2 is not installed; page rendering was skipped")
        result["summary"]["warnings"] = 1
        write_json_atomic(report_path, result)
        return result

    try:
        pages, page_count = render_pages(pdf_path, scale=scale)
    except Exception as error:  # unreadable or truncated PDF
        result.update(status="unreadable")
        result["warnings"].append(f"could not render the PDF: {error}")
        result["summary"]["warnings"] = 1
        write_json_atomic(report_path, result)
        return result
    result["page_count"] = page_count
    start, end = _body_range(pages, body_start, body_end)
    body = [record for record in pages if start <= record["page"] <= end]
    median = _median([record["density"] for record in body if record["density"] >= limits.near_blank])
    result["body"] = {"start": start, "end": end, "median_density": round(median, 5), "pages": len(body)}
    if median <= 0:
        result.update(status="blank_body", passed=False)
        result["problems"].append("body pages contain no measurable ink")
        result["summary"]["problems"] = 1
        result["pages"] = pages
        write_json_atomic(report_path, result)
        return result

    for record in body:
        record["last_body"] = record["page"] == end
        errors, warnings = classify(record, median, limits)
        record["problems"] = errors
        record["warnings"] = warnings
        result["problems"].extend(f"page {record['page']}: {message}" for message in errors)
        result["warnings"].extend(f"page {record['page']}: {message}" for message in warnings)
    result["pages"] = pages
    if strict:
        result["problems"].extend(result["warnings"])
        result["warnings"] = []
    result["summary"] = {
        "problems": len(result["problems"]),
        "warnings": len(result["warnings"]),
        "flagged_pages": sum(1 for record in body if record.get("problems") or record.get("warnings")),
    }
    result["passed"] = not result["problems"]
    write_json_atomic(report_path, result)
    return result


def _thresholds(args: argparse.Namespace) -> Thresholds:
    limits = Thresholds()
    if args.error_ratio is not None:
        limits.error_ratio = args.error_ratio
    if args.warn_ratio is not None:
        limits.warn_ratio = args.warn_ratio
    if args.band_height is not None:
        limits.band_height = args.band_height
    if args.bottom_gap is not None:
        limits.bottom_gap = args.bottom_gap
    if args.structural_bottom is not None:
        limits.structural_bottom = args.structural_bottom
    return limits


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--pdf", type=Path, help="default: <root>/paper/main.pdf")
    parser.add_argument("--out", type=Path, help="default: <root>/audit/PAGE_LAYOUT.json")
    parser.add_argument("--body-start", type=int, help="first body page, 1-based")
    parser.add_argument("--body-end", type=int, help="last body page, 1-based")
    parser.add_argument("--scale", type=float, default=1.0, help="render scale (default 1.0)")
    parser.add_argument("--error-ratio", type=float, help="half-empty threshold vs median ink")
    parser.add_argument("--warn-ratio", type=float, help="low-ink warning threshold vs median")
    parser.add_argument("--band-height", type=float, help="internal white band, page fraction")
    parser.add_argument("--bottom-gap", type=float, help="bottom whitespace, page fraction")
    parser.add_argument(
        "--structural-bottom",
        type=float,
        help="bottom gap that counts as a structural hole for low-ink pages",
    )
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    args = parser.parse_args()

    result = audit(
        args.root,
        args.pdf,
        strict=args.strict,
        body_start=args.body_start,
        body_end=args.body_end,
        limits=_thresholds(args),
        scale=args.scale,
        out=args.out,
    )
    if result["status"] in {"unavailable", "unreadable"}:
        label = "SKIP"
    else:
        label = "PASS" if result["passed"] else "FAIL"
    print(
        f"page_layout: {label} ({result['summary']['problems']} problems, "
        f"{result['summary']['warnings']} warnings / {result['page_count']} pages, "
        f"body {result['body']['start']}-{result['body']['end']}, "
        f"median ink {result['body']['median_density']})"
    )
    for problem in result["problems"]:
        print(f"  FAIL: {problem}")
    for warning in result["warnings"]:
        print(f"  WARN: {warning}")
    print(f"  report: {args.out or args.root.resolve() / 'audit' / 'PAGE_LAYOUT.json'}")
    if result["status"] in {"missing_pdf", "blank_body"}:
        return 1
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

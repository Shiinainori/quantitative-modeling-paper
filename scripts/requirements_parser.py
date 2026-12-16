#!/usr/bin/env python3
"""Extract competition requirements from user-supplied rule and template files.

The parser records evidence and uncertainty; it does not silently turn a
generic modeling convention into a competition rule.
"""

from __future__ import annotations

import argparse
import base64
import os
import re
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from common import read_text, utc_now, write_json_atomic


TEXT_SUFFIXES = {".txt", ".md", ".tex", ".rst", ".html", ".htm"}
PDF_SUFFIXES = {".pdf"}
DOCX_SUFFIXES = {".docx"}
LEGACY_DOC_SUFFIXES = {".doc"}
HEADING_RE = re.compile(
    r"(?m)^\s*(?:#{1,6}\s+|\d+(?:\.\d+)*[、.．]\s*|[一二三四五六七八九十]+[、.]\s*)"
    r"([^\n]{2,120})$"
)
SOURCE_CLASSES = {
    "official_current": 1,
    "official_series": 2,
    "regional": 3,
    "template": 4,
    "user_supplied_unclassified": 5,
    "corpus_observation": 6,
    "fallback": 7,
}


@dataclass
class SourceText:
    path: Path
    text: str
    method: str
    warnings: list[str] = field(default_factory=list)


def _docx_text(path: Path) -> str:
    parts: list[str] = []
    with zipfile.ZipFile(path) as archive:
        for name in ("word/document.xml", "word/header1.xml", "word/footer1.xml"):
            if name not in archive.namelist():
                continue
            root = ElementTree.fromstring(archive.read(name))
            for paragraph in root.iter():
                if not paragraph.tag.endswith("}p"):
                    continue
                chunks = [node.text or "" for node in paragraph.iter() if node.tag.endswith("}t")]
                if chunks:
                    parts.append("".join(chunks))
    return "\n".join(parts)


def _pdf_text(path: Path) -> str:
    try:
        result = subprocess.run(
            ["pdftotext", "-layout", str(path), "-"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout
    except (FileNotFoundError, subprocess.SubprocessError):
        pass
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:
        raise RuntimeError("PDF input requires pdftotext or pypdfium2") from exc
    pdf = pdfium.PdfDocument(str(path))
    return "\n".join(
        pdf[index].get_textpage().get_text_range() for index in range(len(pdf))
    )


def _word_text_copy(path: Path) -> str:
    """Read Microsoft Word's Unicode-text export without guessing the ANSI code page."""
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16").lstrip("\ufeff")
    if raw.count(b"\x00") >= max(1, len(raw) // 8):
        return raw.decode("utf-16-le").lstrip("\ufeff")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Some Word versions ignore the UnicodeText export flag for legacy
        # Chinese .doc files and write the active ANSI code page instead.
        return raw.decode("gb18030", errors="replace")


def _legacy_doc_text(path: Path) -> tuple[str, list[str]]:
    warnings: list[str] = []
    for command in (
        ["antiword", str(path)],
        ["soffice", "--headless", "--convert-to", "txt:Text", "--outdir", str(path.parent), str(path)],
        ["libreoffice", "--headless", "--convert-to", "txt:Text", "--outdir", str(path.parent), str(path)],
    ):
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
        except (FileNotFoundError, subprocess.SubprocessError):
            continue
        if command[0] == "antiword" and result.returncode == 0 and result.stdout.strip():
            return result.stdout, warnings
        converted = path.with_suffix(".txt")
        if command[0] in {"soffice", "libreoffice"} and converted.is_file():
            return converted.read_text(encoding="utf-8", errors="replace"), warnings
    if os.name == "nt":
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "legacy-doc.txt"
            pdf_output = Path(temp_dir) / "legacy-doc.pdf"
            source = str(path).replace("'", "''")
            target = str(output).replace("'", "''")
            pdf_target = str(pdf_output).replace("'", "''")
            script = f"""
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$unicodeSaved = $false
try {{
    $doc = $word.Documents.Open('{source}', $false, $true)
    try {{
        $doc.SaveAs2('{target}', 7)
        $unicodeSaved = $true
    }} catch {{
        $doc.SaveAs2('{pdf_target}', 17)
    }}
    $doc.Close($false)
}} finally {{
    $word.Quit()
}}
if (-not $unicodeSaved -and -not (Test-Path -LiteralPath '{pdf_target}')) {{
    Write-Error 'Word could not export Unicode text or PDF'
    exit 2
}}
"""
            encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
            result = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-WindowStyle",
                    "Hidden",
                    "-EncodedCommand",
                    encoded,
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
            if result.returncode == 0 and output.is_file():
                text = _word_text_copy(output)
                if text.strip():
                    warnings.append("legacy .doc converted through Word Unicode text")
                    return text, warnings
            if result.returncode == 0 and pdf_output.is_file():
                try:
                    text = _pdf_text(pdf_output)
                except RuntimeError as exc:
                    warnings.append(f"Word PDF fallback unavailable: {exc}")
                else:
                    if text.strip():
                        warnings.append("legacy .doc converted through Word PDF export")
                        return text, warnings
            warnings.append(f"Word COM conversion failed: {result.stderr.strip()[:300]}")
    raise RuntimeError(
        "legacy .doc conversion unavailable; provide DOCX/PDF/TXT, install antiword/LibreOffice, or use Microsoft Word on Windows"
    )


def load_source(path: Path) -> SourceText:
    path = path.resolve()
    suffix = path.suffix.lower()
    warnings: list[str] = []
    if suffix in TEXT_SUFFIXES:
        return SourceText(path, read_text(path), "text")
    if suffix in PDF_SUFFIXES:
        return SourceText(path, _pdf_text(path), "pdf-text-layer")
    if suffix in DOCX_SUFFIXES:
        return SourceText(path, _docx_text(path), "docx-ooxml")
    if suffix in LEGACY_DOC_SUFFIXES:
        text, warnings = _legacy_doc_text(path)
        return SourceText(path, text, "legacy-doc-conversion", warnings)
    raise ValueError(f"unsupported requirement source: {path}")


def _lines(text: str) -> list[str]:
    return [re.sub(r"\s+", " ", line).strip() for line in text.splitlines() if line.strip()]


def _matching_evidence(text: str, patterns: tuple[str, ...]) -> list[str]:
    evidence: list[str] = []
    for line in _lines(text):
        if any(re.search(pattern, line, re.I) for pattern in patterns):
            if line not in evidence:
                evidence.append(line[:500])
    return evidence


def _first_match(text: str, patterns: tuple[str, ...], flags: int = re.I) -> str:
    for pattern in patterns:
        match = re.search(pattern, text, flags)
        if match:
            return re.sub(r"\s+", " ", match.group(0)).strip()
    return ""


def extract(source: SourceText) -> tuple[list[dict[str, Any]], list[str]]:
    text = source.text
    requirements: list[dict[str, Any]] = []

    def add(field_name: str, patterns: tuple[str, ...], note: str) -> None:
        evidence = _matching_evidence(text, patterns)
        if not evidence:
            return
        requirements.append(
            {
                "field": field_name,
                "status": "confirmed",
                "evidence": evidence[:6],
                "source": str(source.path),
                "note": note,
            }
        )

    add(
        "submission_format",
        (
            r"(?:文件格式|电子版).{0,120}(?:pdf|word)",
            r"(?:pdf|word).{0,120}(?:文件格式|提交|上交|上传|电子版)",
        ),
        "Submission file format and delivery wording.",
    )
    add(
        "searchable_text",
        (r"(?:不得|不能|禁止).{0,30}扫描", r"(?:文字|文本).{0,20}(?:可读|可检索|清晰)"),
        "Whether scanned images are prohibited or searchable text is required.",
    )
    add(
        "page_limit",
        (r"(?:不超过|不多于|限|控制在|全文).{0,20}\d{1,3}\s*页", r"\d{1,3}\s*页(?:以内|以下|左右)"),
        "Page limit or recommended length. Treat exact scope as unresolved when unclear.",
    )
    add(
        "anonymity",
        (r"(?:匿名|不得|不能|禁止).{0,50}(?:姓名|学校|队号|指导教师)", r"(?:姓名|学校).{0,30}(?:不得|不能)"),
        "Identity and institution concealment requirements.",
    )
    add(
        "abstract_and_keywords",
        (r"摘\s*要", r"关\s*键\s*[词字]"),
        "Whether an abstract and keywords are required; inspect the source for length or content limits.",
    )
    add(
        "references",
        (r"参\s*考\s*文\s*献", r"引\s*用", r"(?:GB/T|APA|MLA|IEEE)"),
        "Reference section, citation style, or citation behavior.",
    )
    add(
        "appendix",
        (r"附\s*录", r"支撑材料", r"程序清单"),
        "Appendix, code, or supporting-material requirements.",
    )
    add(
        "font_and_layout",
        (r"字\s*体", r"字\s*号", r"页边距", r"行\s*距", r"排\s*版"),
        "Typography and page-layout requirements.",
    )
    add(
        "figure_and_table_style",
        (r"图\s*\d|表\s*\d|图题|表题", r"(?:图|表).{0,30}(?:编号|标题|注|字号)", r"(?:彩色|黑白|灰度|颜色)"),
        "Figure/table numbering, caption, color, and print requirements.",
    )
    add(
        "originality",
        (r"原创", r"抄袭", r"重复率", r"学术不端"),
        "Originality and academic-integrity requirements.",
    )
    add(
        "submission_identity",
        (r"报名号", r"参赛队号", r"控制号", r"题号"),
        "Required identifiers on the cover or first page.",
    )

    body_limit_match = re.search(
        r"正文(?:内容)?.{0,80}?(?:不要目录.{0,12})?(?:不超过|不多于|限|控制在)\s*(\d{1,3})\s*页",
        text,
        re.S,
    )
    page_limit = body_limit_match.group(1) if body_limit_match else _first_match(
        text,
        (
            r"(?:不超过|不多于|限|控制在|全文)\s*(\d{1,3})\s*页",
            r"(\d{1,3})\s*页(?:以内|以下)",
        ),
    )
    if page_limit:
        requirements.append(
            {
                "field": "page_limit_value",
                "status": "confirmed",
                "evidence": [page_limit],
                "source": str(source.path),
                "scope": "body" if body_limit_match else "unresolved",
                "note": (
                    "The source explicitly limits the body. Verify whether references are placed before the appendix."
                    if body_limit_match
                    else "Check whether the limit applies to the full document, body, or another segment."
                ),
            }
        )

    body_start_match = re.search(
        r"(?:论文)?从\s*第\s*([0-9一二三四五六七八九十]+)\s*页\s*开始\s*是正文",
        text,
    )
    if body_start_match:
        raw_page = body_start_match.group(1)
        chinese = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
        page = int(raw_page) if raw_page.isdigit() else chinese.get(raw_page)
        if page:
            requirements.append(
                {
                    "field": "printed_body_start_page",
                    "status": "confirmed",
                    "evidence": [body_start_match.group(0)],
                    "source": str(source.path),
                    "note": "Applies to the printed paper when the electronic version omits cover pages; compare the segment definition, not the raw PDF page number.",
                }
            )

    toc_prohibition = re.search(r"(?:不要|不设|无需|不得|不能|禁止)\s*(?:设置|添加|包含|附有)?\s*目录", text)
    if toc_prohibition:
        requirements.append(
            {
                "field": "table_of_contents",
                "status": "confirmed",
                "evidence": [toc_prohibition.group(0)],
                "source": str(source.path),
                "note": "The supplied rules forbid a table of contents.",
            }
        )
    else:
        toc_requirement = re.search(
            r"(?<!不)(?:须|需|应|必须|应当)[^。；\n]{0,12}(?:包含|附有|设置|提供)[^。；\n]{0,6}目录",
            text,
        )
        if toc_requirement:
            requirements.append(
                {
                    "field": "table_of_contents",
                    "status": "confirmed",
                    "evidence": [toc_requirement.group(0)],
                    "source": str(source.path),
                    "note": "The supplied rules require a table of contents.",
                }
            )

    if re.search(r"附录(?:内容)?.{0,20}页数不限", text):
        requirements.append(
            {
                "field": "appendix_page_scope",
                "status": "confirmed",
                "evidence": [re.search(r"附录(?:内容)?.{0,20}页数不限", text).group(0)],
                "source": str(source.path),
                "note": "Appendix pages are outside the body page limit.",
            }
        )

    headings = [re.sub(r"\s+", " ", item).strip() for item in HEADING_RE.findall(text)]
    if headings:
        requirements.append(
            {
                "field": "declared_headings",
                "status": "inferred",
                "evidence": headings[:80],
                "source": str(source.path),
                "note": "Candidate structure extracted from supplied requirements/template, not a universal mandate.",
            }
        )

    unresolved = [
        "Confirm whether page limits include abstract, references, and appendices.",
        "Confirm whether any figure/table palette requirement applies to print or only screen review.",
        "Confirm citation style and whether data/code sources need formal references.",
    ]
    return requirements, unresolved


def merge_sources(
    sources: list[SourceText],
    source_classes: list[str] | None = None,
) -> dict[str, Any]:
    requirements: list[dict[str, Any]] = []
    unresolved: list[str] = []
    warnings: list[str] = []
    classes = list(source_classes or [])
    if classes and len(classes) != len(sources):
        raise ValueError("source_classes must match the number of sources")
    if not classes:
        classes = ["user_supplied_unclassified"] * len(sources)
    invalid = [value for value in classes if value not in SOURCE_CLASSES]
    if invalid:
        raise ValueError(f"unknown source classes: {invalid}")

    for source, source_class in zip(sources, classes):
        found, open_items = extract(source)
        for item in found:
            item["source_class"] = source_class
            item["authority_rank"] = SOURCE_CLASSES[source_class]
        requirements.extend(found)
        unresolved.extend(item for item in open_items if item not in unresolved)
        warnings.extend(source.warnings)
    return {
        "schema_version": 2,
        "generated_at": utc_now(),
        "policy": "User-supplied competition rules and templates override generic skill defaults.",
        "rule_provenance": {
            "classes": SOURCE_CLASSES,
            "interpretation": "Lower authority_rank overrides higher values. Corpus observations and fallbacks are never official rules.",
        },
        "sources": [
            {
                "path": str(source.path),
                "method": source.method,
                "chars": len(source.text),
                "source_class": source_class,
                "authority_rank": SOURCE_CLASSES[source_class],
                "warnings": source.warnings,
            }
            for source, source_class in zip(sources, classes)
        ],
        "requirements": requirements,
        "unresolved": unresolved,
        "warnings": warnings,
    }


def _markdown(result: dict[str, Any]) -> str:
    lines = [
        "# Competition Requirements",
        "",
        "> Extracted from user-supplied sources. Missing evidence remains unresolved; generic defaults are not presented as official rules.",
        "",
        "## Sources",
        "",
    ]
    for source in result["sources"]:
        lines.append(
            f"- `{source['path']}` ({source['method']}, {source['chars']} chars, "
            f"class `{source.get('source_class')}`, rank {source.get('authority_rank')})"
        )
    lines += ["", "## Requirements", ""]
    for index, item in enumerate(result["requirements"], 1):
        lines.append(
            f"### R{index:02d} {item['field']} [{item['status']}; "
            f"{item.get('source_class', 'unclassified')}]"
        )
        lines.append("")
        for evidence in item["evidence"]:
            lines.append(f"- Evidence: {evidence}")
        lines.append(f"- Note: {item['note']}")
        lines.append("")
    lines += ["## Unresolved", ""]
    lines.extend(f"- {item}" for item in result["unresolved"])
    if result["warnings"]:
        lines += ["", "## Warnings", ""]
        lines.extend(f"- {item}" for item in result["warnings"])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", action="append", required=True, type=Path)
    parser.add_argument(
        "--source-class",
        action="append",
        choices=sorted(SOURCE_CLASSES),
        help="Authority class for each --source, in the same order.",
    )
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--markdown", type=Path)
    parser.add_argument("--text-out", type=Path, help="Preserve extracted source text locally for evidence review")
    args = parser.parse_args()

    loaded = [load_source(path) for path in args.source]
    result = merge_sources(loaded, args.source_class)
    write_json_atomic(args.out, result)
    markdown_path = args.markdown or args.out.with_suffix(".md")
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(_markdown(result), encoding="utf-8", newline="\n")
    text_path = args.text_out or args.out.with_suffix(".extracted.txt")
    text_path.parent.mkdir(parents=True, exist_ok=True)
    sections = [
        f"===== {source.path} | {source.method} =====\n\n{source.text.strip()}"
        for source in loaded
    ]
    text_path.write_text("\n\n".join(sections) + "\n", encoding="utf-8", newline="\n")
    print(
        f"requirements_parser: {len(result['requirements'])} requirement groups; "
        f"json={args.out.resolve()}; markdown={markdown_path.resolve()}; text={text_path.resolve()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

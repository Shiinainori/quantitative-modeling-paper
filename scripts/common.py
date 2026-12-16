#!/usr/bin/env python3
"""Shared, standard-library-only utilities for the skill."""

from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterable


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_text(path: Path, default: str = "") -> str:
    try:
        raw = path.read_bytes()
    except OSError:
        return default
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def load_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, ValueError):
        return default


def write_json_atomic(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.tmp{os.getpid()}")
    try:
        with temp.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def slugify(value: str, limit: int = 48) -> str:
    value = unicodedata.normalize("NFKC", value).lower()
    value = re.sub(r"[^\w-]+", "-", value, flags=re.UNICODE).strip("-_")
    return (value or "record")[:limit].strip("-_")


def normalize_title(value: str) -> str:
    value = unicodedata.normalize("NFKC", value or "")
    value = re.sub(r"\\[a-zA-Z]+\*?", " ", value)
    value = re.sub(r"\\[^a-zA-Z]", " ", value)
    value = value.replace("{", " ").replace("}", " ")
    value = value.replace("$", " ").replace("&", " and ")
    value = value.lower()
    value = re.sub(r"[^\w]+", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def title_tokens(value: str) -> set[str]:
    normalized = normalize_title(value)
    tokens = {
        token
        for token in normalized.split()
        if len(token) >= 2 and not token.isdigit()
    }
    han = re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", normalized)
    tokens.update("".join(han[index:index + 2]) for index in range(len(han) - 1))
    return tokens


def title_similarity(left: str, right: str) -> float:
    left_norm = normalize_title(left)
    right_norm = normalize_title(right)
    if not left_norm or not right_norm:
        return 0.0
    if left_norm == right_norm:
        return 1.0
    left_tokens = title_tokens(left)
    right_tokens = title_tokens(right)
    coverage = 0.0
    jaccard = 0.0
    if left_tokens and right_tokens:
        intersection = len(left_tokens & right_tokens)
        coverage = intersection / min(len(left_tokens), len(right_tokens))
        jaccard = intersection / len(left_tokens | right_tokens)
    sequence = SequenceMatcher(None, left_norm, right_norm).ratio()
    return max(coverage, jaccard, sequence)


def normalize_doi(value: str) -> str:
    value = (value or "").strip()
    value = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", value, flags=re.IGNORECASE)
    value = re.sub(r"^doi:\s*", "", value, flags=re.IGNORECASE)
    return value.strip().lower()


def first(value: Any, default: str = "") -> str:
    if isinstance(value, list):
        return str(value[0]) if value else default
    return str(value) if value not in (None, "") else default


def split_names(values: Iterable[str]) -> list[str]:
    return [str(value).strip() for value in values if str(value).strip()]


_BIB_START = re.compile(r"@(\w+)\s*\{", re.IGNORECASE)


def parse_bibtex(text: str) -> list[dict[str, Any]]:
    """Parse the common BibTeX subset used by papers without external packages."""
    records: list[dict[str, Any]] = []
    cursor = 0
    while True:
        match = _BIB_START.search(text, cursor)
        if not match:
            break
        entry_type = match.group(1).lower()
        if entry_type in {"comment", "string", "preamble"}:
            cursor = match.end()
            continue

        opening = text.find("{", match.start())
        depth = 0
        end = -1
        in_quote = False
        escaped = False
        index = opening
        while index < len(text):
            char = text[index]
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"' and depth == 1:
                in_quote = not in_quote
            elif not in_quote and char == "{":
                depth += 1
            elif not in_quote and char == "}":
                depth -= 1
                if depth == 0:
                    end = index
                    break
            index += 1

        if end < 0:
            raw = text[match.start():]
            cursor = len(text)
        else:
            raw = text[match.start():end + 1]
            cursor = end + 1

        inner = raw[raw.find("{") + 1:]
        key, separator, body = inner.partition(",")
        if not separator:
            continue
        key = key.strip()
        fields: dict[str, str] = {}
        for field_match in re.finditer(r"(?m)([A-Za-z][\w-]*)\s*=\s*", body):
            name = field_match.group(1).lower()
            value_start = field_match.end()
            if value_start >= len(body):
                continue
            if body[value_start] == "{":
                value_end = _balanced_value_end(body, value_start, "{", "}")
                value = body[value_start + 1:value_end]
            elif body[value_start] == '"':
                value_end = _quoted_value_end(body, value_start)
                value = body[value_start + 1:value_end]
            else:
                bare_end = value_start
                while bare_end < len(body) and body[bare_end] not in ",\n\r":
                    bare_end += 1
                value = body[value_start:bare_end]
            fields[name] = re.sub(r"\s+", " ", value).strip()

        records.append(
            {
                "type": entry_type,
                "key": key,
                "fields": fields,
                "raw": raw,
                "title": _latex_plain(fields.get("title", "")),
                "doi": normalize_doi(fields.get("doi", "")),
            }
        )
    return records


def _balanced_value_end(text: str, start: int, opening: str, closing: str) -> int:
    depth = 0
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
        elif char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return index
    return len(text)


def _quoted_value_end(text: str, start: int) -> int:
    escaped = False
    depth = 0
    for index in range(start + 1, len(text)):
        char = text[index]
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth = max(0, depth - 1)
        elif char == '"' and depth == 0:
            return index
    return len(text)


def _latex_plain(value: str) -> str:
    value = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", " ", value)
    value = re.sub(r"\\[^a-zA-Z]", " ", value)
    value = value.replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", value).strip()


def citation_keys(paper_root: Path) -> set[str]:
    keys: set[str] = set()
    if not paper_root.exists():
        return keys
    pattern = re.compile(
        r"\\(?:[A-Za-z]*cite[A-Za-z]*\*?|nocite)"
        r"(?:\s*\[[^\]]*\]){0,2}\s*\{([^{}]+)\}"
    )
    for path in paper_root.rglob("*.tex"):
        text = read_text(path)
        for match in pattern.finditer(text):
            for key in match.group(1).split(","):
                key = key.strip()
                if key and key != "*":
                    keys.add(key)
    return keys


def manual_bib_items(paper_root: Path) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    if not paper_root.exists():
        return items
    pattern = re.compile(r"\\bibitem(?:\[[^\]]*\])?\s*\{([^{}]+)\}(.*?)(?=\\bibitem|\\end\{thebibliography\})", re.S)
    for path in paper_root.rglob("*.tex"):
        text = read_text(path)
        for match in pattern.finditer(text):
            items.append(
                {
                    "key": match.group(1).strip(),
                    "raw": re.sub(r"\s+", " ", match.group(2)).strip(),
                    "source": str(path),
                }
            )
    return items

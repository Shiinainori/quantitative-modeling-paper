#!/usr/bin/env python3
"""Search, resolve, and audit scholarly references with retained evidence."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from common import (
    citation_keys,
    first,
    load_json,
    manual_bib_items,
    normalize_doi,
    normalize_title,
    parse_bibtex,
    read_text,
    sha256_bytes,
    sha256_file,
    slugify,
    title_similarity,
    title_tokens,
    utc_now,
    write_json_atomic,
)


USER_AGENT_ENV = "QUANTITATIVE_MODELING_PAPER_USER_AGENT"
DEFAULT_USER_AGENT = "quantitative-modeling-paper/0.7.0 literature verification"


def configured_user_agent(value: str | None = None) -> str:
    selected = value if value is not None else os.environ.get(USER_AGENT_ENV, "")
    return selected.strip() or DEFAULT_USER_AGENT


USER_AGENT = configured_user_agent()
TIMEOUT = 20
MATCH_THRESHOLD = 0.82
REQUIRED_RECORD_FIELDS = ("record_id", "provider", "provider_id", "title", "retrieved_at")
CLAIM_REQUIRED_FIELDS = (
    "claim_id",
    "citation_key",
    "claim_text",
    "locator",
    "source_scope",
    "support_note",
    "status",
)
CLAIM_SOURCE_SCOPES = {"metadata", "abstract", "full-text", "dataset"}
CLAIM_STATUSES = {"supported", "supported_metadata_only"}
PLACEHOLDER_RE = re.compile(
    r"\[(?:VERIFY|CITATION NEEDED|TO VERIFY|待核实|需补充文献)\]"
    r"|\b(?:TODO|TBD|FIXME)\b",
    re.IGNORECASE,
)


class ProviderError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def request_bytes(url: str, headers: dict[str, str] | None = None) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise ProviderError(f"HTTP {exc.code} for {url}", exc.code) from exc
    except Exception as exc:  # noqa: BLE001 - network boundary
        raise ProviderError(f"{type(exc).__name__}: {exc}") from exc


def request_json(url: str) -> Any:
    body = request_bytes(url)
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProviderError(f"invalid JSON from {url}: {exc}") from exc


def openalex_url(query: str, limit: int) -> str:
    return (
        "https://api.openalex.org/works?"
        + urllib.parse.urlencode({"search": query, "per-page": min(max(limit, 1), 50)})
    )


def crossref_search_url(query: str, limit: int) -> str:
    params = {"query.bibliographic": query, "rows": min(max(limit, 1), 50)}
    mailto = os.environ.get("CROSSREF_MAILTO", "").strip()
    if mailto:
        params["mailto"] = mailto
    return "https://api.crossref.org/works?" + urllib.parse.urlencode(params)


def crossref_doi_url(doi: str) -> str:
    return "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="")


def datacite_doi_url(doi: str) -> str:
    return "https://api.datacite.org/dois/" + urllib.parse.quote(doi, safe="")


def arxiv_search_url(query: str, limit: int) -> str:
    params = {
        "search_query": f"all:{query}",
        "start": 0,
        "max_results": min(max(limit, 1), 50),
        "sortBy": "relevance",
    }
    return "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)


def arxiv_id_url(arxiv_id: str) -> str:
    return "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {"id_list": arxiv_id, "max_results": 1}
    )


def _openalex_record(item: dict[str, Any], query: str) -> dict[str, Any]:
    work_id = first(item.get("id", "")).rstrip("/").rsplit("/", 1)[-1]
    authors = []
    for authorship in item.get("authorships", []) or []:
        author = authorship.get("author", {})
        name = first(author.get("display_name", ""))
        if name:
            authors.append(name)
    location = item.get("primary_location") or {}
    source = location.get("source") or {}
    doi = normalize_doi(first(item.get("doi", "")))
    return {
        "record_id": f"openalex:{work_id}",
        "provider": "openalex",
        "provider_id": work_id,
        "query": query,
        "retrieved_at": utc_now(),
        "status": "provider_record",
        "title": first(item.get("display_name", item.get("title", ""))),
        "authors": authors,
        "year": item.get("publication_year"),
        "venue": first(source.get("display_name", "")),
        "doi": doi,
        "url": first(item.get("id", "")),
        "type": first(item.get("type", "")),
    }


def _crossref_record(item: dict[str, Any], query: str) -> dict[str, Any]:
    doi = normalize_doi(first(item.get("DOI", "")))
    authors = []
    for author in item.get("author", []) or []:
        name = " ".join(
            part for part in (first(author.get("given", "")), first(author.get("family", ""))) if part
        )
        if not name:
            name = first(author.get("name", "")) or first(author.get("literal", ""))
        if name:
            authors.append(name)
    issued = item.get("issued", {}).get("date-parts", [])
    year = issued[0][0] if issued and issued[0] else None
    return {
        "record_id": f"crossref:{doi}" if doi else f"crossref:{slugify(first(item.get('URL', '')))}",
        "provider": "crossref",
        "provider_id": doi or first(item.get("URL", "")),
        "query": query,
        "retrieved_at": utc_now(),
        "status": "provider_record",
        "title": first(item.get("title", "")),
        "authors": authors,
        "year": year,
        "venue": first(item.get("container-title", "")),
        "doi": doi,
        "url": first(item.get("URL", "")),
        "type": first(item.get("type", "")),
    }


def _datacite_record(item: dict[str, Any], query: str) -> dict[str, Any]:
    attributes = item.get("attributes", {}) or {}
    doi = normalize_doi(first(attributes.get("doi", "")))
    creators = []
    for creator in attributes.get("creators", []) or []:
        name = first(creator.get("name", ""))
        if not name:
            name = " ".join(
                part
                for part in (first(creator.get("givenName", "")), first(creator.get("familyName", "")))
                if part
            )
        if name:
            creators.append(name)
    year = None
    publication_year = attributes.get("publicationYear")
    if isinstance(publication_year, int):
        year = publication_year
    return {
        "record_id": f"datacite:{doi}",
        "provider": "datacite",
        "provider_id": doi,
        "query": query,
        "retrieved_at": utc_now(),
        "status": "provider_record",
        "title": first((attributes.get("titles") or [{}])[0].get("title", "")),
        "authors": creators,
        "year": year,
        "venue": first(attributes.get("publisher", "")),
        "doi": doi,
        "url": first(attributes.get("url", "")),
        "type": first(attributes.get("types", {}).get("resourceTypeGeneral", "")),
    }


def _arxiv_records(body: bytes, query: str) -> list[dict[str, Any]]:
    try:
        root = ET.fromstring(body)
    except ET.ParseError as exc:
        raise ProviderError(f"invalid arXiv XML: {exc}") from exc
    namespace = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    records = []
    for entry in root.findall("atom:entry", namespace):
        entry_id = first(entry.findtext("atom:id", default="", namespaces=namespace))
        arxiv_id = entry_id.rstrip("/").rsplit("/", 1)[-1]
        doi = normalize_doi(first(entry.findtext("arxiv:doi", default="", namespaces=namespace)))
        authors = [
            first(author.findtext("atom:name", default="", namespaces=namespace))
            for author in entry.findall("atom:author", namespace)
        ]
        published = first(entry.findtext("atom:published", default="", namespaces=namespace))
        records.append(
            {
                "record_id": f"arxiv:{arxiv_id}",
                "provider": "arxiv",
                "provider_id": arxiv_id,
                "query": query,
                "retrieved_at": utc_now(),
                "status": "provider_record",
                "title": re.sub(
                    r"\s+",
                    " ",
                    first(entry.findtext("atom:title", default="", namespaces=namespace)),
                ).strip(),
                "authors": [name for name in authors if name],
                "year": int(published[:4]) if re.match(r"\d{4}", published) else None,
                "venue": "arXiv",
                "doi": doi,
                "url": entry_id,
                "type": "preprint",
            }
        )
    return records


def _save_raw(raw_dir: Path, provider: str, query: str, body: bytes) -> Path:
    raw_dir.mkdir(parents=True, exist_ok=True)
    stamp = re.sub(r"[^0-9A-Za-z]+", "", utc_now())[:20]
    path = raw_dir / f"{stamp}-{provider}-{slugify(query)}.raw"
    counter = 1
    while path.exists():
        path = raw_dir / f"{stamp}-{provider}-{slugify(query)}-{counter}.raw"
        counter += 1
    path.write_bytes(body)
    return path


def _attach_raw(
    records: list[dict[str, Any]],
    raw_path: Path,
    ledger_dir: Path,
) -> None:
    relative = os.path.relpath(raw_path, ledger_dir)
    digest = sha256_file(raw_path)
    for record in records:
        record["raw_file"] = relative.replace(os.sep, "/")
        record["raw_sha256"] = digest


def append_ledger(ledger: Path, records: list[dict[str, Any]]) -> int:
    if not records:
        return 0
    ledger.parent.mkdir(parents=True, exist_ok=True)
    existing_ids = {record.get("record_id") for record in load_ledger(ledger)}
    written = 0
    with ledger.open("a", encoding="utf-8", newline="\n") as stream:
        for record in records:
            if record.get("record_id") in existing_ids:
                continue
            stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
            existing_ids.add(record.get("record_id"))
            written += 1
    return written


def load_ledger(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not path.is_file():
        return records
    for line_number, line in enumerate(read_text(path).splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
        if isinstance(value, dict):
            records.append(value)
    return records


def load_claims(path: Path) -> list[dict[str, Any]]:
    claims: list[dict[str, Any]] = []
    if not path.is_file():
        return claims
    for line_number, line in enumerate(read_text(path).splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid claim JSON: {exc}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"{path}:{line_number}: claim must be a JSON object")
        claims.append(value)
    return claims


def _compact_claim_text(value: str) -> str:
    return re.sub(r"\s+", "", value).replace("~", "")


def search(
    query: str,
    provider: str,
    limit: int,
    ledger: Path,
    raw_dir: Path | None,
) -> tuple[list[dict[str, Any]], Path | None]:
    selected = provider
    if selected == "auto":
        selected = "openalex"

    try:
        if selected == "openalex":
            url = openalex_url(query, limit)
            body = request_bytes(url)
            payload = json.loads(body.decode("utf-8"))
            records = [
                _openalex_record(item, query)
                for item in payload.get("results", [])
                if item.get("display_name")
            ]
        elif selected == "crossref":
            url = crossref_search_url(query, limit)
            body = request_bytes(url)
            payload = json.loads(body.decode("utf-8"))
            records = [
                _crossref_record(item, query)
                for item in payload.get("message", {}).get("items", [])
                if first(item.get("title", ""))
            ]
        elif selected == "arxiv":
            url = arxiv_search_url(query, limit)
            body = request_bytes(url)
            records = _arxiv_records(body, query)
        else:
            raise ValueError(f"unsupported provider: {selected}")
    except (ProviderError, json.JSONDecodeError) as exc:
        if provider == "auto" and selected == "openalex":
            return search(query, "crossref", limit, ledger, raw_dir)
        raise

    records = records[:limit]
    raw_path = None
    if records:
        raw_path = _save_raw(raw_dir or ledger.parent / "raw", selected, query, body)
        _attach_raw(records, raw_path, ledger.parent)
        for record in records:
            record["source_api"] = url
        append_ledger(ledger, records)
    return records, raw_path


def resolve_doi(doi: str, ledger: Path, raw_dir: Path | None, query: str = "") -> dict[str, Any]:
    normalized = normalize_doi(doi)
    if not normalized:
        raise ValueError("empty DOI")
    failures: list[str] = []
    for provider, url, converter in (
        ("crossref", crossref_doi_url(normalized), lambda data: _crossref_record(data.get("message", {}), query or normalized)),
        ("datacite", datacite_doi_url(normalized), lambda data: _datacite_record(data, query or normalized)),
    ):
        try:
            body = request_bytes(url)
            payload = json.loads(body.decode("utf-8"))
            record = converter(payload)
            record["source_api"] = url
            raw_path = _save_raw(raw_dir or ledger.parent / "raw", provider, normalized, body)
            _attach_raw([record], raw_path, ledger.parent)
            append_ledger(ledger, [record])
            return record
        except ProviderError as exc:
            failures.append(str(exc))
            if exc.status not in (404, 410):
                break
        except json.JSONDecodeError as exc:
            failures.append(str(exc))
            break
    raise ProviderError("DOI could not be resolved: " + " | ".join(failures))


def resolve_online(record: dict[str, Any]) -> tuple[str, str, float]:
    """Return (state, detail, similarity)."""
    expected_title = first(record.get("title", ""))
    doi = normalize_doi(first(record.get("doi", "")))
    provider = first(record.get("provider", "")).lower()
    provider_id = first(record.get("provider_id", ""))
    unavailable = False
    not_found = False

    if doi:
        for url in (crossref_doi_url(doi), datacite_doi_url(doi)):
            try:
                payload = request_json(url)
                if "message" in payload:
                    item = payload["message"]
                    title = first(item.get("title", ""))
                else:
                    attributes = payload.get("attributes", {}) or {}
                    titles = attributes.get("titles") or [{}]
                    title = first(titles[0].get("title", ""))
                similarity = title_similarity(expected_title, title)
                if similarity < MATCH_THRESHOLD:
                    return "metadata_mismatch", f"resolved title differs: {title}", similarity
                return "verified", "resolved by DOI registry", similarity
            except ProviderError as exc:
                if exc.status in (404, 410):
                    not_found = True
                else:
                    unavailable = True
        if unavailable:
            return "unavailable", "DOI registry request failed", 0.0
        if not_found:
            return "not_found", "DOI not returned by Crossref or DataCite", 0.0

    if provider == "openalex":
        work_id = provider_id.rsplit("/", 1)[-1]
        try:
            payload = request_json(f"https://api.openalex.org/works/{urllib.parse.quote(work_id)}")
            title = first(payload.get("display_name", ""))
            similarity = title_similarity(expected_title, title)
            if similarity < MATCH_THRESHOLD:
                return "metadata_mismatch", f"resolved title differs: {title}", similarity
            return "verified", "resolved by OpenAlex id", similarity
        except ProviderError as exc:
            return ("not_found" if exc.status in (404, 410) else "unavailable", str(exc), 0.0)

    if provider == "arxiv":
        try:
            body = request_bytes(arxiv_id_url(provider_id))
            entries = _arxiv_records(body, provider_id)
            if not entries:
                return "not_found", "arXiv id returned no record", 0.0
            similarity = title_similarity(expected_title, entries[0]["title"])
            if similarity < MATCH_THRESHOLD:
                return "metadata_mismatch", f"resolved title differs: {entries[0]['title']}", similarity
            return "verified", "resolved by arXiv id", similarity
        except ProviderError as exc:
            return ("not_found" if exc.status in (404, 410) else "unavailable", str(exc), 0.0)

    if doi:
        return "unavailable", "DOI resolution failed without an authoritative response", 0.0
    return "unavailable", "provider has no online resolver in this tool", 0.0


def _raw_evidence(record: dict[str, Any], ledger: Path) -> tuple[bool, str]:
    raw_file = first(record.get("raw_file", ""))
    expected = first(record.get("raw_sha256", ""))
    if not raw_file or not expected:
        return False, "missing raw_file/raw_sha256"
    path = (ledger.parent / raw_file).resolve()
    try:
        path.relative_to(ledger.parent.resolve())
    except ValueError:
        return False, "raw_file escapes the ledger directory"
    if not path.is_file():
        return False, f"raw evidence missing: {raw_file}"
    actual = sha256_file(path)
    if actual != expected:
        return False, "raw evidence hash mismatch"
    return True, "raw evidence hash matches"


def _record_is_structurally_verified(record: dict[str, Any], ledger: Path) -> tuple[bool, str]:
    for field in REQUIRED_RECORD_FIELDS:
        if not record.get(field):
            return False, f"ledger record missing {field}"
    if record.get("provider") not in {"openalex", "crossref", "datacite", "arxiv"}:
        return False, f"untrusted provider: {record.get('provider')}"
    return _raw_evidence(record, ledger)


def _match_record(
    entry: dict[str, Any],
    records: list[dict[str, Any]],
) -> tuple[dict[str, Any] | None, float, str]:
    entry_title = entry.get("title", "")
    entry_doi = normalize_doi(entry.get("doi", ""))
    if entry_doi:
        for record in records:
            if normalize_doi(first(record.get("doi", ""))) == entry_doi:
                return record, 1.0, "doi"
    best_record = None
    best_score = 0.0
    for record in records:
        score = title_similarity(entry_title, first(record.get("title", "")))
        if score > best_score:
            best_record = record
            best_score = score
    if best_record is not None and best_score >= MATCH_THRESHOLD:
        return best_record, best_score, "title"
    return None, best_score, "none"


def _match_manual_item(
    item: dict[str, str],
    records: list[dict[str, Any]],
) -> tuple[dict[str, Any] | None, float]:
    raw = normalize_title(item.get("raw", ""))
    raw_tokens = title_tokens(raw)
    best = None
    best_score = 0.0
    for record in records:
        title = first(record.get("title", ""))
        title_norm = normalize_title(title)
        title_tokens_set = title_tokens(title)
        if not title_norm or not title_tokens_set:
            continue
        if title_norm in raw:
            score = 1.0
        else:
            coverage = len(title_tokens_set & raw_tokens) / len(title_tokens_set)
            score = max(coverage, title_similarity(title, item.get("raw", "")))
        if score > best_score:
            best = record
            best_score = score
    return (best, best_score) if best_score >= MATCH_THRESHOLD else (None, best_score)


def _paper_text(paper: Path) -> str:
    if paper.is_file():
        return read_text(paper)
    if not paper.exists():
        return ""
    return "\n".join(read_text(path) for path in sorted(paper.rglob("*.tex")))


def audit(args: argparse.Namespace) -> int:
    ledger = args.ledger.resolve()
    paper = args.paper.resolve()
    report_path = (args.report or (ledger.parent / "LITERATURE_AUDIT.json")).resolve()
    problems: list[str] = []
    warnings: list[str] = []

    try:
        records = load_ledger(ledger)
    except ValueError as exc:
        problems.append(str(exc))
        records = []

    bib_records: list[dict[str, Any]] = []
    if args.bib and args.bib.is_file():
        bib_records = parse_bibtex(read_text(args.bib.resolve()))
    elif args.bib:
        warnings.append(f"BibTeX file does not exist: {args.bib}")

    manual_items = manual_bib_items(paper)
    bibliography = bib_records + [
        {
            "type": "manual",
            "key": item["key"],
            "title": "",
            "doi": "",
            "fields": {},
            "raw": item,
            "manual": item,
        }
        for item in manual_items
    ]

    if not bibliography and not args.allow_empty:
        problems.append("no bibliography entries found")

    keys = [entry.get("key", "") for entry in bibliography]
    duplicate_keys = sorted({key for key in keys if key and keys.count(key) > 1})
    if duplicate_keys:
        problems.append(f"duplicate bibliography keys: {duplicate_keys}")

    text = _paper_text(paper)
    placeholders = sorted(set(match.group(0) for match in PLACEHOLDER_RE.finditer(text)))
    if placeholders:
        problems.append(f"unresolved placeholders in paper: {placeholders}")

    cited = citation_keys(paper)
    bib_keys = {entry.get("key", "") for entry in bibliography}
    missing_keys = sorted(key for key in cited if key not in bib_keys)
    if missing_keys:
        problems.append(f"cited keys missing from bibliography: {missing_keys}")
    uncited = sorted(key for key in bib_keys if key and key not in cited)
    if uncited and not args.allow_uncited:
        problems.append(f"bibliography keys not cited in paper: {uncited}")

    claim_path = args.claims.resolve() if args.claims else (ledger.parent / "CITATION_CLAIMS.jsonl")
    claims: list[dict[str, Any]] = []
    claim_results: list[dict[str, Any]] = []
    if cited:
        if not claim_path.is_file():
            message = f"citation claim ledger is missing: {claim_path}"
            if args.strict and not args.allow_missing_claims:
                problems.append(message)
            else:
                warnings.append(message)
        else:
            try:
                claims = load_claims(claim_path)
            except ValueError as exc:
                problems.append(str(exc))
            compact_paper = _compact_claim_text(text)
            claim_ids = [first(claim.get("claim_id", "")) for claim in claims]
            duplicate_claim_ids = sorted(
                {claim_id for claim_id in claim_ids if claim_id and claim_ids.count(claim_id) > 1}
            )
            if duplicate_claim_ids:
                problems.append(f"duplicate citation claim ids: {duplicate_claim_ids}")
            for claim in claims:
                claim_id = first(claim.get("claim_id", "")) or "<missing-id>"
                claim_key = first(claim.get("citation_key", ""))
                claim_text = first(claim.get("claim_text", ""))
                locator = first(claim.get("locator", ""))
                scope = first(claim.get("source_scope", ""))
                support_note = first(claim.get("support_note", ""))
                status = first(claim.get("status", ""))
                claim_problems: list[str] = []
                missing_fields = [field for field in CLAIM_REQUIRED_FIELDS if not claim.get(field)]
                if missing_fields:
                    claim_problems.append(f"missing fields: {missing_fields}")
                if claim_key and claim_key not in cited:
                    claim_problems.append(f"citation key is not cited in paper: {claim_key}")
                if claim_key and claim_key not in bib_keys:
                    claim_problems.append(f"citation key is absent from bibliography: {claim_key}")
                if scope and scope not in CLAIM_SOURCE_SCOPES:
                    claim_problems.append(f"unsupported source_scope: {scope}")
                if status and status not in CLAIM_STATUSES:
                    claim_problems.append(f"unsupported claim status: {status}")
                compact_claim = _compact_claim_text(claim_text)
                if len(compact_claim) < 8:
                    claim_problems.append("claim_text is too short to identify a supported sentence")
                elif compact_claim not in compact_paper:
                    claim_problems.append("claim_text does not occur in the paper sources")
                if locator and len(locator.strip()) < 4:
                    claim_problems.append("locator is too short to identify support")
                if support_note and len(support_note.strip()) < 12:
                    claim_problems.append("support_note is too short to explain the supported scope")
                if claim_problems:
                    problems.extend(f"[claim:{claim_id}] {item}" for item in claim_problems)
                claim_results.append(
                    {
                        "claim_id": claim_id,
                        "citation_key": claim_key,
                        "source_scope": scope,
                        "status": "pass" if not claim_problems else "fail",
                        "problems": claim_problems,
                    }
                )
            claimed_keys = {first(claim.get("citation_key", "")) for claim in claims}
            missing_claim_keys = sorted(key for key in cited if key not in claimed_keys)
            if missing_claim_keys:
                problems.append(f"cited keys without a claim locator: {missing_claim_keys}")
    elif claims:
        warnings.append("citation claim ledger exists but the paper has no citations")

    entry_results: list[dict[str, Any]] = []
    used_record_ids: set[str] = set()
    online_cache: dict[str, tuple[str, str, float]] = {}

    for entry in bibliography:
        key = entry.get("key", "")
        if entry.get("type") == "manual":
            matched, score = _match_manual_item(entry.get("manual", {}), records)
            match_method = "manual-title-match"
        else:
            matched, score, match_method = _match_record(entry, records)

        result: dict[str, Any] = {
            "key": key,
            "title": entry.get("title", ""),
            "doi": normalize_doi(entry.get("doi", "")),
            "match_method": match_method,
            "match_score": round(score, 4),
            "record_id": matched.get("record_id") if matched else None,
            "status": "fail",
            "structural_evidence": "",
            "online_state": "skipped",
            "online_detail": "",
            "online_title_similarity": None,
        }

        if matched is None:
            result["status"] = "unmatched"
            problems.append(f"[{key}] no trusted ledger record matches title (score={score:.3f})")
            entry_results.append(result)
            continue

        used_record_ids.add(first(matched.get("record_id", "")))
        structurally_ok, structural_detail = _record_is_structurally_verified(matched, ledger)
        result["structural_evidence"] = structural_detail
        if not structurally_ok:
            result["status"] = "unverified_ledger"
            problems.append(f"[{key}] {structural_detail}")
            entry_results.append(result)
            continue

        if args.online in {"required", "auto"}:
            record_id = first(matched.get("record_id", ""))
            if record_id not in online_cache:
                try:
                    online_cache[record_id] = resolve_online(matched)
                except Exception as exc:  # noqa: BLE001 - provider boundary
                    online_cache[record_id] = ("unavailable", f"{type(exc).__name__}: {exc}", 0.0)
            state, detail, similarity = online_cache[record_id]
            result["online_state"] = state
            result["online_detail"] = detail
            result["online_title_similarity"] = round(similarity, 4)
            if state != "verified":
                if args.online == "required":
                    result["status"] = state
                    problems.append(f"[{key}] online verification: {state}: {detail}")
                else:
                    warnings.append(f"[{key}] online verification unavailable: {state}: {detail}")
            else:
                result["status"] = "pass"
        else:
            result["online_state"] = "offline"
            result["status"] = "pass"

        entry_results.append(result)

    unused_records = [
        record.get("record_id", "")
        for record in records
        if record.get("record_id") and record.get("record_id") not in used_record_ids
    ]
    if unused_records:
        warnings.append(f"{len(unused_records)} ledger records are not used in the final bibliography")

    if args.strict and not cited and not args.allow_empty:
        problems.append("strict audit found no citations")

    passed = not problems
    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "passed": passed,
        "mode": {
            "strict": bool(args.strict),
            "online": args.online,
            "allow_empty": bool(args.allow_empty),
            "allow_uncited": bool(args.allow_uncited),
        },
        "ledger": str(ledger),
        "claims": str(claim_path),
        "bib": str(args.bib.resolve()) if args.bib else None,
        "paper": str(paper),
        "summary": {
            "ledger_records": len(records),
            "bibliography_entries": len(bibliography),
            "cited_keys": len(cited),
            "verified_entries": sum(1 for item in entry_results if item["status"] == "pass"),
            "problem_count": len(problems),
            "warning_count": len(warnings),
            "claim_records": len(claims),
            "verified_claims": sum(1 for item in claim_results if item["status"] == "pass"),
        },
        "problems": problems,
        "warnings": warnings,
        "entries": entry_results,
        "claim_entries": claim_results,
    }
    write_json_atomic(report_path, report)

    print(
        f"literature_gate: {'PASS' if passed else 'FAIL'} "
        f"({report['summary']['verified_entries']}/{len(bibliography)} entries verified, "
        f"online={args.online}, strict={bool(args.strict)})"
    )
    for problem in problems:
        print(f"  FAIL: {problem}")
    for warning in warnings:
        print(f"  WARN: {warning}")
    print(f"  report: {report_path}")
    return 0 if passed else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    search_parser = subparsers.add_parser("search", help="search a scholarly provider and retain the raw response")
    search_parser.add_argument("query")
    search_parser.add_argument("--provider", choices=["auto", "openalex", "crossref", "arxiv"], default="auto")
    search_parser.add_argument("--limit", type=int, default=10)
    search_parser.add_argument("--ledger", type=Path, default=Path("references/literature.jsonl"))
    search_parser.add_argument("--raw-dir", type=Path)

    doi_parser = subparsers.add_parser("doi", help="resolve a DOI through Crossref or DataCite")
    doi_parser.add_argument("doi")
    doi_parser.add_argument("--ledger", type=Path, default=Path("references/literature.jsonl"))
    doi_parser.add_argument("--raw-dir", type=Path)

    audit_parser = subparsers.add_parser("audit", help="match bibliography entries to trusted ledger records")
    audit_parser.add_argument("--ledger", type=Path, default=Path("references/literature.jsonl"))
    audit_parser.add_argument(
        "--claims",
        type=Path,
        help="JSONL claim ledger; defaults to CITATION_CLAIMS.jsonl beside the literature ledger",
    )
    audit_parser.add_argument("--bib", type=Path, default=Path("paper/references.bib"))
    audit_parser.add_argument("--paper", type=Path, default=Path("paper"))
    audit_parser.add_argument("--report", type=Path)
    audit_parser.add_argument("--online", choices=["off", "auto", "required"], default="auto")
    audit_parser.add_argument("--strict", action="store_true")
    audit_parser.add_argument("--allow-empty", action="store_true")
    audit_parser.add_argument("--allow-uncited", action="store_true")
    audit_parser.add_argument("--allow-missing-claims", action="store_true")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "audit":
        return audit(args)

    ledger = args.ledger.resolve()
    ledger.parent.mkdir(parents=True, exist_ok=True)
    raw_dir = args.raw_dir.resolve() if args.raw_dir else ledger.parent / "raw"

    try:
        if args.command == "search":
            records, raw_path = search(
                args.query,
                args.provider,
                args.limit,
                ledger,
                raw_dir,
            )
            print(
                json.dumps(
                    {
                        "status": "ok",
                        "query": args.query,
                        "provider": records[0]["provider"] if records else args.provider,
                        "records": len(records),
                        "ledger": str(ledger),
                        "raw": str(raw_path) if raw_path else None,
                    },
                    ensure_ascii=False,
                )
            )
            for record in records:
                print(
                    f"  {record['record_id']} | {record.get('year') or '?'} | "
                    f"{record['title']} | {record.get('doi') or record.get('url')}"
                )
            return 0 if records else 1

        record = resolve_doi(args.doi, ledger, raw_dir)
        print(
            json.dumps(
                {
                    "status": "ok",
                    "record_id": record["record_id"],
                    "title": record["title"],
                    "doi": record.get("doi"),
                    "ledger": str(ledger),
                },
                ensure_ascii=False,
            )
        )
        return 0
    except (ProviderError, ValueError, json.JSONDecodeError) as exc:
        print(f"literature_gate: FAIL: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

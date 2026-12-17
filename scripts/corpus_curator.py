#!/usr/bin/env python3
"""Build a lawful, rate-limited registry of public modeling-paper examples.

The tool caches public index/article pages for local analysis, records requests,
and extracts links and metadata. It does not bypass paywalls, CAPTCHAs, or login
walls, and it does not send paper-page images into the conversation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from common import read_text, write_json_atomic


USER_AGENT_ENV = "QUANTITATIVE_MODELING_PAPER_USER_AGENT"
DEFAULT_USER_AGENT = (
    "quantitative-modeling-paper/0.7.2-beta "
    "(public educational benchmark; respectful crawl)"
)


def configured_user_agent(value: str | None = None) -> str:
    selected = value if value is not None else os.environ.get(USER_AGENT_ENV, "")
    return selected.strip() or DEFAULT_USER_AGENT


USER_AGENT = configured_user_agent()
PAPER_RE = re.compile(
    r"(?P<year>20\d{2}).{0,80}?(?P<problem>[A-E])\s*题论文展示(?:\s*[（(](?P<paper>[A-Z]\d+)[）)])?",
    re.I,
)
IMAGE_RE = re.compile(
    r"(?P<paper>[A-E]\d+)_(?:页面_)?(?P<page>\d+)(?:\.(?:jpe?g|png))?",
    re.I,
)
LEARNING_BOUNDARY = {
    "learning_scope": [
        "expression",
        "reasoning_logic",
        "problem_formulation",
        "argument_structure",
    ],
    "layout_use": "forbidden",
    "layout_authority": "current_user_template_or_committee_rules_only",
    "competition_isolation": (
        "Summarize writing observations per competition. Do not blend papers from "
        "different competitions into one style rule set."
    ),
}


@dataclass
class Link:
    href: str
    text: str = ""
    title: str = ""


@dataclass
class PageInfo:
    title: str = ""
    description: str = ""
    links: list[Link] = field(default_factory=list)
    images: list[Link] = field(default_factory=list)


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.info = PageInfo()
        self._anchor: dict[str, str] | None = None
        self._title_parts: list[str] = []
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() == "a" and values.get("href"):
            self._anchor = {"href": values["href"], "title": values.get("title", "")}
        elif tag.lower() == "img" and values.get("src"):
            self.info.images.append(Link(values["src"], title=values.get("alt", "")))
        elif tag.lower() == "meta":
            name = values.get("name", "").lower()
            if name == "description":
                self.info.description = values.get("content", "").strip()
        elif tag.lower() == "title":
            self._in_title = True

    def handle_data(self, data: str) -> None:
        if self._anchor is not None:
            self._anchor["text"] = self._anchor.get("text", "") + data
        if self._in_title:
            self._title_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._anchor is not None:
            text = re.sub(r"\s+", " ", self._anchor.get("text", "")).strip()
            self.info.links.append(
                Link(self._anchor["href"], text=text, title=self._anchor.get("title", "").strip())
            )
            self._anchor = None
        elif tag.lower() == "title":
            self._in_title = False
            self.info.title = re.sub(r"\s+", " ", "".join(self._title_parts)).strip()


def parse_html(text: str) -> PageInfo:
    parser = PageParser()
    parser.feed(text)
    return parser.info


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


class Curator:
    def __init__(self, out_dir: Path, delay: float, timeout: int) -> None:
        self.out_dir = out_dir.resolve()
        self.cache_dir = self.out_dir / "cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.delay = max(delay, 1.0)
        self.timeout = timeout
        self.last_request = 0.0
        self.requests: list[dict[str, Any]] = []
        self.robots: dict[str, dict[str, Any]] = {}

    def _wait(self) -> None:
        elapsed = time.monotonic() - self.last_request
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)

    def _robots_for(self, url: str) -> urllib.robotparser.RobotFileParser:
        parts = urllib.parse.urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin in self.robots:
            parser = urllib.robotparser.RobotFileParser()
            parser.parse(self.robots[origin]["lines"])
            return parser
        robots_url = urllib.parse.urljoin(origin, "/robots.txt")
        status = 0
        lines: list[str] = []
        self._wait()
        request = urllib.request.Request(robots_url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                status = response.status
                lines = response.read().decode("utf-8", errors="replace").splitlines()
        except urllib.error.HTTPError as exc:
            status = exc.code
        except urllib.error.URLError:
            status = 0
        self.last_request = time.monotonic()
        self.robots[origin] = {
            "url": robots_url,
            "status": status,
            "digest": hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest(),
            "lines": lines,
            "policy": "robots available" if status == 200 and lines else "robots absent/empty",
        }
        parser = urllib.robotparser.RobotFileParser()
        parser.parse(lines)
        return parser

    def allowed(self, url: str) -> bool:
        return self._robots_for(url).can_fetch(USER_AGENT, url)

    def fetch(self, url: str, suffix: str = ".html") -> tuple[str, Path]:
        if not self.allowed(url):
            raise PermissionError(f"robots policy disallows: {url}")
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
        cache_path = self.cache_dir / f"{digest}{suffix}"
        if cache_path.is_file():
            body = cache_path.read_text(encoding="utf-8", errors="replace")
            self.requests.append(
                {"at": _timestamp(), "url": url, "cache": "hit", "bytes": len(body.encode("utf-8"))}
            )
            return body, cache_path
        self._wait()
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
                status = response.status
                content_type = response.headers.get("Content-Type", "")
        except urllib.error.HTTPError as exc:
            self.last_request = time.monotonic()
            self.requests.append({"at": _timestamp(), "url": url, "status": exc.code, "cache": "miss"})
            raise RuntimeError(f"HTTP {exc.code} for {url}") from exc
        self.last_request = time.monotonic()
        body = raw.decode("utf-8", errors="replace")
        cache_path.write_text(body, encoding="utf-8", newline="\n")
        self.requests.append(
            {
                "at": _timestamp(),
                "url": url,
                "status": status,
                "content_type": content_type,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "cache": "miss",
                "cache_file": str(cache_path),
            }
        )
        return body, cache_path

    def fetch_binary(self, url: str, suffix: str = ".jpg") -> Path:
        if not self.allowed(url):
            raise PermissionError(f"robots policy disallows: {url}")
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
        cache_path = self.cache_dir / f"{digest}{suffix}"
        if cache_path.is_file():
            self.requests.append(
                {"at": _timestamp(), "url": url, "cache": "hit", "bytes": cache_path.stat().st_size}
            )
            return cache_path
        self._wait()
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            raw = response.read()
            status = response.status
            content_type = response.headers.get("Content-Type", "")
        self.last_request = time.monotonic()
        cache_path.write_bytes(raw)
        self.requests.append(
            {
                "at": _timestamp(),
                "url": url,
                "status": status,
                "content_type": content_type,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "cache": "miss",
                "cache_file": str(cache_path),
            }
        )
        return cache_path

    def save_logs(self) -> None:
        write_json_atomic(
            self.out_dir / "REQUEST_POLICY.json",
            {
                "user_agent": USER_AGENT,
                "minimum_delay_seconds": self.delay,
                "robots": list(self.robots.values()),
                "restrictions": [
                    "public pages only",
                    "no login, CAPTCHA, paywall, or access-control bypass",
                    "cache locally; do not redistribute full pages or paper images",
                ],
            },
        )
        with (self.out_dir / "REQUEST_LOG.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
            for item in self.requests:
                handle.write(json.dumps(item, ensure_ascii=False) + "\n")


def _match_paper(link: Link, year: str | None, problem: str | None) -> dict[str, str] | None:
    haystack = f"{link.title} {link.text}".strip()
    match = PAPER_RE.search(haystack)
    if not match:
        return None
    found_year = match.group("year")
    found_problem = match.group("problem").upper()
    if year and found_year != year:
        return None
    if problem and found_problem != problem.upper():
        return None
    paper_id = (match.group("paper") or "").upper()
    if not paper_id:
        suffix = re.search(r"([A-E]\d{2,5})(?:\D|$)", haystack, re.I)
        paper_id = suffix.group(1).upper() if suffix else ""
    return {
        "year": found_year,
        "problem": found_problem,
        "paper_id": paper_id,
        "title": haystack,
    }


def discover(args: argparse.Namespace) -> dict[str, Any]:
    competition = str(getattr(args, "competition", "") or "").strip() or "unclassified"
    curator = Curator(args.out, args.delay, args.timeout)
    candidates: dict[str, dict[str, Any]] = {}
    index_pages: list[dict[str, Any]] = []
    for supplied_url in args.index_url:
        body, cache_path = curator.fetch(supplied_url)
        info = parse_html(body)
        index_pages.append(
            {
                "url": supplied_url,
                "cache_file": str(cache_path),
                "title": info.title,
                "description": info.description,
            }
        )
        for link in info.links:
            metadata = _match_paper(link, args.year, args.problem)
            if metadata is None:
                continue
            url = urllib.parse.urljoin(supplied_url, link.href)
            candidates[url] = {**metadata, "competition": competition, "url": url}

    for seed_url in args.paper_url:
        body, cache_path = curator.fetch(seed_url)
        info = parse_html(body)
        metadata = _match_paper(Link("", title=info.title, text=info.title), args.year, args.problem)
        if metadata is None:
            continue
        candidates[seed_url] = {
            **metadata,
            "competition": competition,
            "url": seed_url,
            "seed_page": str(cache_path),
        }

    selected = sorted(
        candidates.values(),
        key=lambda item: (item["year"], item["paper_id"], item["url"]),
        reverse=True,
    )[: args.max_papers]
    registry: list[dict[str, Any]] = []
    for candidate in selected:
        body, cache_path = curator.fetch(candidate["url"])
        info = parse_html(body)
        image_urls: list[dict[str, Any]] = []
        for image in info.images:
            match = IMAGE_RE.fullmatch(image.title.strip())
            if not match:
                continue
            image_urls.append(
                {
                    "page": int(match.group("page")),
                    "alt": image.title.strip(),
                    "url": urllib.parse.urljoin(candidate["url"], image.href),
                }
            )
        image_urls.sort(key=lambda item: item["page"])
        if args.visual_pages > 0:
            for item in image_urls[: args.visual_pages]:
                suffix = Path(urllib.parse.urlsplit(item["url"]).path).suffix or ".jpg"
                try:
                    item["cache_file"] = str(curator.fetch_binary(item["url"], suffix))
                except Exception as exc:  # noqa: BLE001 - external site boundary
                    item["cache_error"] = f"{type(exc).__name__}: {exc}"
        registry.append(
            {
                **candidate,
                "article_cache": str(cache_path),
                "page_title": info.title,
                "copyright_notice": info.description,
                "visual_pages": image_urls,
                "license_note": "Analyze locally; do not redistribute full text or page images.",
                **LEARNING_BOUNDARY,
            }
        )
    curator.save_logs()
    result = {
        "schema_version": 1,
        "generated_at": _timestamp(),
        "filters": {
            "competition": competition,
            "year": args.year,
            "problem": args.problem,
            "max_papers": args.max_papers,
        },
        "index_pages": index_pages,
        "papers": registry,
        "robots": list(curator.robots.values()),
        "usage_limits": {
            "full_text_in_context": False,
            "image_in_context": False,
            "max_context_chunk_chars": 6000,
            "quote_limit_words_per_work": 25,
        },
    }
    write_json_atomic(args.out / "SOURCE_REGISTRY.json", result)
    (args.out / "SOURCE_REGISTRY.md").write_text(_registry_markdown(result), encoding="utf-8", newline="\n")
    return result


def _registry_markdown(result: dict[str, Any]) -> str:
    competition = result.get("filters", {}).get("competition", "unclassified")
    lines = [
        "# Source Registry",
        "",
        "> Public benchmark metadata only. Full pages and images remain in the local cache and must not be pasted into the conversation.",
        "",
        "## Policy",
        "",
        f"- Competition: `{competition}`",
        f"- User-Agent: `{USER_AGENT}`",
        f"- Context chunk ceiling: {result['usage_limits']['max_context_chunk_chars']} characters",
        "- Visual pages: OCR/vision locally; do not call `view_image` on benchmark pages in the writing session.",
        "- Learning scope: expression, reasoning logic, problem formulation, and argument structure only.",
        "- Layout use is forbidden. Fonts, margins, page breaks, TOC, cover, and figure placement come only from the user's current template or organizer rules.",
        "",
        "## Papers",
        "",
    ]
    grouped: dict[str, list[dict[str, Any]]] = {}
    for paper in result["papers"]:
        grouped.setdefault(str(paper.get("competition", "unclassified")), []).append(paper)
    for group_name in sorted(grouped):
        lines += [
            f"## Competition: {group_name}",
            "",
        ]
        for paper in grouped[group_name]:
            lines += [
                f"### {paper['year']} {paper['problem']}题 {paper['paper_id'] or 'unknown-id'}",
                "",
                f"- Competition: {paper.get('competition', 'unclassified')}",
                f"- Title: {paper['title']}",
                f"- URL: {paper['url']}",
                f"- Local cache: `{paper['article_cache']}`",
                f"- Visual pages: {len(paper['visual_pages'])}",
                f"- Copyright: {paper['copyright_notice'] or 'not declared on page'}",
                f"- Learning scope: {', '.join(paper.get('learning_scope', []))}",
                f"- Layout use: {paper.get('layout_use', 'forbidden')}",
                "",
            ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-url", action="append", required=True, help="Public index page; repeat to merge sources")
    parser.add_argument("--paper-url", action="append", default=[], help="Direct public article page when an index is dynamic")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument(
        "--competition",
        required=True,
        help="Competition name for corpus isolation, e.g. 高教社杯, MCM/ICM, 长三角, 亚太杯",
    )
    parser.add_argument("--year")
    parser.add_argument("--problem", choices=["A", "B", "C", "D", "E", "a", "b", "c", "d", "e"])
    parser.add_argument("--max-papers", type=int, default=6)
    parser.add_argument("--visual-pages", type=int, default=0, help="Cache only the first N visual pages per paper for local OCR")
    parser.add_argument("--delay", type=float, default=2.0, help="Minimum seconds between requests; values below 1 are raised to 1")
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    result = discover(args)
    print(
        f"corpus_curator: {len(result['papers'])} papers; registry={args.out / 'SOURCE_REGISTRY.json'}; "
        f"log={args.out / 'REQUEST_LOG.jsonl'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

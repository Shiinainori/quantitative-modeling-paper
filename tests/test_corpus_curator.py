from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from corpus_curator import (
    DEFAULT_USER_AGENT,
    IMAGE_RE,
    Link,
    _match_paper,
    configured_user_agent,
    discover,
    parse_html,
)
import corpus_curator as corpus_module


class CorpusCuratorTests(unittest.TestCase):
    def test_parses_official_article_metadata(self):
        html = '''
        <html><head><title>2026 A题论文 A20</title>
        <meta name="description" content="未经组委会许可，请勿转载。"></head>
        <body>
        <a href="/paper/20.shtml"
           title="2026高教社杯全国大学生数学建模竞赛A题论文展示（A20）">A20</a>
        <img src="/page-0.jpg" alt="A020_0">
        </body></html>
        '''
        info = parse_html(html)
        self.assertEqual(info.description, "未经组委会许可，请勿转载。")
        link = info.links[0]
        metadata = _match_paper(link, "2026", "A")
        self.assertIsNotNone(metadata)
        self.assertEqual(metadata["paper_id"], "A20")
        self.assertEqual(info.images[0].title, "A020_0")

    def test_filter_rejects_wrong_problem(self):
        link = Link("/b", title="2025高教社杯全国大学生数学建模竞赛B题论文展示（B01）")
        self.assertIsNone(_match_paper(link, "2025", "A"))

    def test_visual_page_name_with_chinese_marker_and_extension(self):
        match = IMAGE_RE.fullmatch("A196_页面_01.jpg")
        self.assertIsNotNone(match)
        self.assertEqual(match.group("paper"), "A196")
        self.assertEqual(match.group("page"), "01")

    def test_user_agent_is_neutral_and_configurable(self):
        self.assertEqual(configured_user_agent(""), DEFAULT_USER_AGENT)
        self.assertEqual(
            configured_user_agent("quantitative-modeling-paper-test/1.0"),
            "quantitative-modeling-paper-test/1.0",
        )
        vendor = bytes.fromhex("436f646578").decode("ascii")
        self.assertNotIn(vendor, DEFAULT_USER_AGENT)

    def test_discover_records_competition_and_learning_boundary(self):
        index_html = '''
        <html><head><title>2026 高教社杯优秀论文</title></head><body>
        <a href="https://example.test/paper"
           title="2026高教社杯全国大学生数学建模竞赛A题论文展示（A20）">A20</a>
        </body></html>
        '''
        article_html = '''
        <html><head><title>2026 A题论文 A20</title>
        <meta name="description" content="未经组委会许可，请勿转载。"></head><body>
        <img src="/page-0.jpg" alt="A020_0">
        </body></html>
        '''

        class FakeCurator:
            def __init__(self, out_dir, delay, timeout):
                self.robots = {}
                self.out_dir = Path(out_dir)

            def fetch(self, url, suffix=".html"):
                pages = {
                    "https://example.test/index": index_html,
                    "https://example.test/paper": article_html,
                }
                return pages[url], self.out_dir / "cache" / (url.rsplit("/", 1)[-1] + suffix)

            def save_logs(self):
                return None

        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "corpus"
            args = argparse.Namespace(
                index_url=["https://example.test/index"],
                paper_url=[],
                out=out,
                year="2026",
                problem="A",
                max_papers=3,
                visual_pages=0,
                delay=2.0,
                timeout=30,
                competition="高教社杯",
            )
            original = corpus_module.Curator
            corpus_module.Curator = FakeCurator
            try:
                result = discover(args)
            finally:
                corpus_module.Curator = original

            self.assertEqual(result["filters"]["competition"], "高教社杯")
            self.assertEqual(len(result["papers"]), 1)
            paper = result["papers"][0]
            self.assertEqual(paper["competition"], "高教社杯")
            self.assertEqual(paper["layout_use"], "forbidden")
            self.assertIn("expression", paper["learning_scope"])
            self.assertIn("problem_formulation", paper["learning_scope"])
            registry = json.loads((out / "SOURCE_REGISTRY.json").read_text(encoding="utf-8"))
            self.assertEqual(registry["papers"][0]["competition"], "高教社杯")
            markdown = (out / "SOURCE_REGISTRY.md").read_text(encoding="utf-8")
            self.assertIn("## Competition: 高教社杯", markdown)
            self.assertIn("Layout use is forbidden", markdown)

    def test_cli_requires_competition_classification(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "corpus_curator.py"
        result = subprocess.run(
            [
                sys.executable,
                str(script),
                "--index-url",
                "https://example.test/index",
                "--out",
                str(Path(tempfile.gettempdir()) / "unused-corpus"),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--competition", result.stderr)


if __name__ == "__main__":
    unittest.main()

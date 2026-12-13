from __future__ import annotations

import sys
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
    parse_html,
)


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


if __name__ == "__main__":
    unittest.main()

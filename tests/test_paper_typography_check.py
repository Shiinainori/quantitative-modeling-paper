from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import paper_typography_check as ptc  # noqa: E402


def _abstract_font(size: float, count: int = 30) -> list[tuple[str, float, float]]:
    chars = [("摘", 10.5, 700.0), ("要", 10.5, 700.0)]
    chars.extend(("字", size, 640.0) for _ in range(count))
    return chars


class PaperTypographyCheckTest(unittest.TestCase):
    def test_title_and_matching_abstract_pass(self) -> None:
        chars = [("题", 22.0, 760.0) for _ in range(8)] + _abstract_font(12.0)
        result = ptc.evaluate(chars, [12.0] * 200, 842.0, ptc.Thresholds())
        self.assertTrue(result["title_present"])
        self.assertTrue(result["font_match"])
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["title_size"], 22.0)
        self.assertAlmostEqual(result["title_top_fraction"], (842.0 - 760.0) / 842.0, places=3)

    def test_missing_title_fails(self) -> None:
        result = ptc.evaluate(_abstract_font(12.0), [12.0] * 200, 842.0, ptc.Thresholds())
        self.assertFalse(result["title_present"])
        self.assertTrue(any("missing title" in error for error in result["errors"]))

    def test_abstract_smaller_than_body_fails(self) -> None:
        chars = [("题", 22.0, 760.0) for _ in range(8)] + _abstract_font(10.5)
        result = ptc.evaluate(chars, [12.0] * 200, 842.0, ptc.Thresholds())
        self.assertFalse(result["font_match"])
        self.assertTrue(any("abstract font size" in error for error in result["errors"]))

    def test_title_below_abstract_heading_does_not_count(self) -> None:
        chars = [("题", 22.0, 600.0) for _ in range(8)] + _abstract_font(12.0)
        result = ptc.evaluate(chars, [12.0] * 200, 842.0, ptc.Thresholds())
        self.assertFalse(result["title_present"])

    def test_missing_pdf_fails_and_records_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = ptc.audit(root, out=root / "audit" / "TYPOGRAPHY.json")
        self.assertEqual(result["status"], "missing_pdf")
        self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()

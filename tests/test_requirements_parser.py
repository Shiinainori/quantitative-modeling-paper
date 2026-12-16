from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from requirements_parser import _word_text_copy, load_source, merge_sources


class RequirementsParserTests(unittest.TestCase):
    def test_reads_word_unicode_text_export(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "word.txt"
            path.write_bytes("论文必须提交 PDF，不得出现姓名和学校。".encode("utf-16"))
            self.assertIn("PDF", _word_text_copy(path))
            self.assertIn("姓名", _word_text_copy(path))

    def test_reads_legacy_word_ansi_export(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "word.txt"
            path.write_bytes("论文必须提交 PDF，不得出现姓名和学校。".encode("gb18030"))
            self.assertIn("提交", _word_text_copy(path))
            self.assertIn("学校", _word_text_copy(path))

    def test_extracts_format_limits_and_unresolved_scope(self):
        text = """
参赛作品必须提交 PDF 电子版，不得使用扫描件，正文文字可读。
论文全文不超过 25 页。
论文不得出现姓名、学校和指导教师。
图题和表题需编号，彩色图应可在黑白打印下区分。
参考文献按 GB/T 7714 标注。
"""
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "rules.md"
            path.write_text(text, encoding="utf-8")
            result = merge_sources([load_source(path)])
        fields = {item["field"] for item in result["requirements"]}
        self.assertTrue(
            {"submission_format", "searchable_text", "page_limit", "anonymity", "references"}
            <= fields
        )
        self.assertTrue(any("page" in item.lower() for item in result["unresolved"]))
        self.assertTrue(any("palette" in item.lower() for item in result["unresolved"]))

    def test_generic_electronic_submission_is_not_a_file_format_rule(self):
        text = "参赛队分别提交纸质版和电子版论文。电子版文件格式为PDF或者Word格式之一。"
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "rules.md"
            path.write_text(text, encoding="utf-8")
            result = merge_sources([load_source(path)])
        format_rules = [item for item in result["requirements"] if item["field"] == "submission_format"]
        self.assertEqual(len(format_rules), 1)
        self.assertIn("PDF", format_rules[0]["evidence"][0])

    def test_file_format_sentence_survives_long_parenthetical_clause(self):
        text = (
            "参赛论文电子版内容必须与纸质版内容及格式（包括附录）完全一致；"
            "必须是一个单独的文件，文件格式为PDF或者Word格式之一。"
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "rules.md"
            path.write_text(text, encoding="utf-8")
            result = merge_sources([load_source(path)])
        format_rules = [item for item in result["requirements"] if item["field"] == "submission_format"]
        self.assertEqual(len(format_rules), 1)
        self.assertIn("PDF", format_rules[0]["evidence"][0])

    def test_body_page_rule_keeps_source_class_and_scope(self):
        text = "论文从第四页开始是正文内容（不要目录，不超过30页）；正文之后是论文附录（页数不限）。"
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "rules.md"
            path.write_text(text, encoding="utf-8")
            result = merge_sources([load_source(path)], ["official_current"])
        page_rule = next(item for item in result["requirements"] if item["field"] == "page_limit_value")
        self.assertEqual(page_rule["scope"], "body")
        self.assertEqual(page_rule["source_class"], "official_current")
        self.assertTrue(any(item["field"] == "printed_body_start_page" for item in result["requirements"]))

    def test_explicit_table_of_contents_requirement_is_distinguished_from_silence(self):
        with tempfile.TemporaryDirectory() as temp:
            required_path = Path(temp) / "required.md"
            required_path.write_text("论文必须包含目录，并在正文前单独列出。", encoding="utf-8")
            required = merge_sources([load_source(required_path)])
            required_rule = next(
                item for item in required["requirements"] if item["field"] == "table_of_contents"
            )
            self.assertEqual(required_rule["status"], "confirmed")
            self.assertIn("require", required_rule["note"])

            silent_path = Path(temp) / "silent.md"
            silent_path.write_text("论文正文不超过30页，提交PDF。", encoding="utf-8")
            silent = merge_sources([load_source(silent_path)])
            self.assertFalse(any(item["field"] == "table_of_contents" for item in silent["requirements"]))


if __name__ == "__main__":
    unittest.main()

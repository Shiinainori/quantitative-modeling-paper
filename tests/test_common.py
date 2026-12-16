from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from common import read_text


class CommonTextTests(unittest.TestCase):
    def test_reads_utf8_sig_and_preserves_chinese(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "utf8.tex"
            path.write_bytes("\ufeff摘要：关键结果为 12.34 元。".encode("utf-8"))
            text = read_text(path)
            self.assertIn("摘要", text)
            self.assertIn("12.34", text)
            self.assertFalse(text.startswith("\ufeff"))

    def test_reads_legacy_chinese_encoding(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "legacy.tex"
            path.write_bytes("摘要：关键结果为 12.34 元。".encode("gb18030"))
            text = read_text(path)
            self.assertIn("摘要", text)
            self.assertIn("12.34", text)


if __name__ == "__main__":
    unittest.main()

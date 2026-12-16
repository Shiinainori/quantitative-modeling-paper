from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from self_check import audit


class SelfCheckTests(unittest.TestCase):
    def test_portable_report_contains_no_host_path(self):
        root = Path(__file__).resolve().parents[1]
        result = audit(root)
        self.assertEqual(result["skill_root"], ".")
        self.assertEqual(result["skill_root_name"], "quantitative-modeling-paper-v0-7-1")
        self.assertNotIn(str(Path.home()), json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()

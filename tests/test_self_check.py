from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from self_check import audit, skill_names_compatible


class SelfCheckTests(unittest.TestCase):
    def test_versioned_repository_and_skill_names_share_a_family(self):
        self.assertTrue(
            skill_names_compatible(
                "quantitative-modeling-paper-v0-5",
                "quantitative-modeling-paper-v0-7-3-beta",
            )
        )
        self.assertTrue(
            skill_names_compatible(
                "quantitative-modeling-paper-v0-7-1",
                "quantitative-modeling-paper-v0-7-3-beta",
            )
        )
        self.assertFalse(
            skill_names_compatible(
                "unrelated-modeling-paper-v0-5",
                "quantitative-modeling-paper-v0-7-1",
            )
        )

    def test_portable_report_contains_no_host_path(self):
        root = Path(__file__).resolve().parents[1]
        result = audit(root)
        self.assertEqual(result["skill_root"], ".")
        self.assertEqual(result["skill_root_name"], root.name)
        self.assertEqual(result["skill_name"], "quantitative-modeling-paper-v0-7-3-beta")
        self.assertTrue(result["passed"])
        self.assertNotIn(str(Path.home()), json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()

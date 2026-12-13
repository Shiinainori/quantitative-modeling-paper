from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from skill_manifest import build_manifest, verify_manifest, write_manifest


class SkillManifestTests(unittest.TestCase):
    def test_manifest_is_sorted_portable_and_excludes_caches(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "assets").mkdir()
            (root / "assets" / "b.txt").write_text("b", encoding="utf-8")
            (root / "a.txt").write_text("a", encoding="utf-8")
            (root / "Z.txt").write_text("z", encoding="utf-8")
            (root / "__pycache__").mkdir()
            (root / "__pycache__" / "ignored.pyc").write_bytes(b"x")
            output = root / "MANIFEST.sha256"
            count = write_manifest(root, output)
            rows = output.read_text(encoding="utf-8").splitlines()
            self.assertEqual(count, 3)
            self.assertEqual(
                [row.rsplit("  ", 1)[1] for row in rows],
                ["Z.txt", "a.txt", "assets/b.txt"],
            )
            self.assertEqual(build_manifest(root), rows)
            self.assertNotIn(str(root), output.read_text(encoding="utf-8"))
            self.assertEqual(verify_manifest(root, output), [])
            (root / "a.txt").write_text("changed", encoding="utf-8")
            self.assertTrue(verify_manifest(root, output))


if __name__ == "__main__":
    unittest.main()

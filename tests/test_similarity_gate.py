from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = SKILL_ROOT / "scripts" / "workflow_check.py"


def valid_audit(root: Path) -> dict:
    pdf = root / "paper" / "main.pdf"
    return {
        "schema_version": 1,
        "kind": "local_text_similarity_screening",
        "local_only": True,
        "network_access": False,
        "external_service_called": False,
        "threshold_percent": 15,
        "threshold_source": "user_specified",
        "threshold_explicit": True,
        "candidate": str(pdf.resolve()),
        "reference_corpus": str((root / "references" / "corpus.md").resolve()),
        "metrics": {
            "external_similarity_percent": 4,
            "max_source_similarity_percent": 3,
            "internal_duplication_percent": 0,
        },
        "candidate_inventory": [{"path": "main.pdf", "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()}],
        "unreadable_reference_files": [],
        "limitations": ["Local corpus only; no external service was called."],
        "passed": True,
    }


def execute(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(WORKFLOW), "--root", str(root), "--stage", "similarity"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


class SimilarityWorkflowGateTests(unittest.TestCase):
    def prepare(self, root: Path) -> None:
        (root / "paper").mkdir(parents=True)
        (root / "references").mkdir(parents=True)
        (root / "paper" / "main.pdf").write_bytes(b"%PDF-1.4\nfixture\n%%EOF\n")
        (root / "references" / "corpus.md").write_text("fixture corpus\n", encoding="utf-8")

    def write_audit(self, root: Path, audit: dict) -> None:
        (root / "references" / "SIMILARITY_AUDIT.json").write_text(json.dumps(audit), encoding="utf-8")

    def test_valid_local_audit_passes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.prepare(root)
            self.write_audit(root, valid_audit(root))
            result = execute(root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_missing_audit_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.prepare(root)
            result = execute(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("local similarity audit exists", result.stdout)

    def test_non_user_threshold_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.prepare(root)
            audit = valid_audit(root)
            audit["threshold_source"] = "skill_default"
            self.write_audit(root, audit)
            result = execute(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("threshold was explicitly supplied by the user", result.stdout)

    def test_external_similarity_above_threshold_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.prepare(root)
            audit = valid_audit(root)
            audit["metrics"]["external_similarity_percent"] = 20
            self.write_audit(root, audit)
            result = execute(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("within the user threshold", result.stdout)

    def test_external_service_use_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.prepare(root)
            audit = valid_audit(root)
            audit["external_service_called"] = True
            self.write_audit(root, audit)
            result = execute(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("called no external service", result.stdout)

    def test_unreadable_reference_file_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.prepare(root)
            audit = valid_audit(root)
            audit["unreadable_reference_files"] = ["scanned.pdf"]
            self.write_audit(root, audit)
            result = execute(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("all local reference files yielded screenable text", result.stdout)


if __name__ == "__main__":
    unittest.main()

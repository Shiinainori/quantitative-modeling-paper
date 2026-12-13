from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
INIT = SKILL_ROOT / "scripts" / "init_project.py"
WORKFLOW = SKILL_ROOT / "scripts" / "workflow_check.py"


class WorkflowCheckTests(unittest.TestCase):
    def test_initializer_creates_resumable_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            result = subprocess.run(
                [sys.executable, str(INIT), "--root", str(root), "--title", "Test Project"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((root / "PROJECT_STATE.json").is_file())
            self.assertTrue((root / "inputs" / "SOURCES.json").is_file())
            self.assertTrue((root / "paper" / "sections").is_dir())
            self.assertTrue((root / "PAPER_ARGUMENT_PLAN.md").is_file())
            (root / "analysis" / "PROBLEM_TYPE.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "primary_type": "resource_optimization_uncertainty",
                        "classification_evidence": ["fixture capability vocabulary"],
                    }
                ),
                encoding="utf-8",
            )

            intake = subprocess.run(
                [sys.executable, str(WORKFLOW), "--root", str(root), "--stage", "intake"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(intake.returncode, 0, intake.stdout + intake.stderr)

    def test_empty_capability_items_fail_analysis_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            subprocess.run(
                [sys.executable, str(INIT), "--root", str(root), "--title", "Test Project"],
                check=True,
                capture_output=True,
                text=True,
            )
            analysis = root / "analysis" / "PROBLEM_ANALYSIS.md"
            analysis.write_text(
                "# Problem Analysis\n"
                "## Problem understanding\n"
                "## Subproblems\n"
                "## Assumptions\n"
                "## Validation strategy\n"
                "## Capability map\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(WORKFLOW), "--root", str(root), "--stage", "analysis"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            report = json.loads((root / "audit" / "WORKFLOW_CHECK.json").read_text(encoding="utf-8"))
            self.assertFalse(report["passed"])

    def test_analysis_gate_accepts_complete_contract(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            subprocess.run(
                [sys.executable, str(INIT), "--root", str(root), "--title", "Test Project"],
                check=True,
                capture_output=True,
                text=True,
            )
            (root / "analysis" / "PROBLEM_ANALYSIS.md").write_text(
                "# Problem Analysis\n"
                "## Problem understanding\n"
                "## Subproblems\n"
                "## Assumptions\n"
                "## Validation strategy\n"
                "## Capability map\n",
                encoding="utf-8",
            )
            (root / "analysis" / "CAPABILITY_CHECKLIST.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "capabilities": [
                            {
                                "id": "Q1-C1",
                                "name": "feasible result",
                                "falsifiable_check": "all constraint residuals <= 1e-6",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(WORKFLOW), "--root", str(root), "--stage", "analysis"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()

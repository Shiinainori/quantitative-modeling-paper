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
if str(SKILL_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from workflow_check import _layout_policy_checks, run_stage


class WorkflowCheckTests(unittest.TestCase):
    def _initialize(self, root: Path) -> None:
        subprocess.run(
            [
                sys.executable,
                str(INIT),
                "--root",
                str(root),
                "--title",
                "Test Project",
                "--gate-profile",
                "legacy",
            ],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        sections = root / "paper" / "sections"
        sections.mkdir(parents=True, exist_ok=True)
        (root / "paper" / "main.tex").write_text(
            "\\documentclass{article}\n\\begin{document}\n\\input{sections/intro}\n\\end{document}\n",
            encoding="utf-8",
        )
        (sections / "intro.tex").write_text("A minimal manuscript fixture.\n", encoding="utf-8")
        authority_path = root / "analysis" / "FORMAT_AUTHORITY.json"
        authority = json.loads(authority_path.read_text(encoding="utf-8"))
        authority.update(
            {
                "status": "confirmed",
                "confirmed_by": "user",
                "user_response": "测试夹具：用户确认正文连续排版、无目录、A4 纸、宋体正文、黑体标题。",
            }
        )
        authority_path.write_text(json.dumps(authority, ensure_ascii=False), encoding="utf-8")

    def test_initializer_creates_blocked_format_authority(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            subprocess.run(
                [
                    sys.executable,
                    str(INIT),
                    "--root",
                    str(root),
                    "--title",
                    "Test Project",
                    "--gate-profile",
                    "legacy",
                ],
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            authority = json.loads(
                (root / "analysis" / "FORMAT_AUTHORITY.json").read_text(encoding="utf-8")
            )
            self.assertEqual(authority["status"], "blocked")
            self.assertIsNone(authority["confirmed_by"])
            checks = {item["name"]: item for item in run_stage(root, "writing")}
            self.assertFalse(checks["user-confirmed format authority exists before writing"]["passed"])
            self.assertFalse(checks["user-confirmed format authority exists before writing"]["detail"]["has_user_evidence"])
            compile_checks = {item["name"]: item for item in run_stage(root, "compile")}
            self.assertFalse(compile_checks["format authority is user-confirmed before compilation"]["passed"])

    def test_assistant_cannot_confirm_format_authority(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            authority_path = root / "analysis" / "FORMAT_AUTHORITY.json"
            authority = json.loads(authority_path.read_text(encoding="utf-8"))
            authority["confirmed_by"] = "assistant"
            authority_path.write_text(json.dumps(authority, ensure_ascii=False), encoding="utf-8")
            checks = {item["name"]: item for item in run_stage(root, "writing")}
            self.assertFalse(checks["user-confirmed format authority exists before writing"]["passed"])
            self.assertFalse(checks["user-confirmed format authority exists before writing"]["detail"]["confirmed_by_user"])

    def test_confirmed_authority_without_user_evidence_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            authority_path = root / "analysis" / "FORMAT_AUTHORITY.json"
            authority = json.loads(authority_path.read_text(encoding="utf-8"))
            authority["user_response"] = ""
            authority["template"] = None
            authority["committee_rules"] = []
            authority_path.write_text(json.dumps(authority, ensure_ascii=False), encoding="utf-8")
            checks = {item["name"]: item for item in run_stage(root, "writing")}
            self.assertFalse(checks["user-confirmed format authority exists before writing"]["passed"])
            self.assertFalse(checks["user-confirmed format authority exists before writing"]["detail"]["has_user_evidence"])

    def test_template_file_evidence_satisfies_format_authority(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            template = root / "inputs" / "template.tex"
            template.write_text("\\documentclass{article}\n", encoding="utf-8")
            authority_path = root / "analysis" / "FORMAT_AUTHORITY.json"
            authority = json.loads(authority_path.read_text(encoding="utf-8"))
            authority["user_response"] = ""
            authority["template"] = {"path": "inputs/template.tex", "kind": "template"}
            authority_path.write_text(json.dumps(authority, ensure_ascii=False), encoding="utf-8")
            checks = {item["name"]: item for item in run_stage(root, "writing")}
            self.assertTrue(checks["user-confirmed format authority exists before writing"]["passed"])

    def test_committee_rules_file_evidence_satisfies_format_authority(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            rules = root / "inputs" / "committee-rules.txt"
            rules.write_text("A4, no table of contents.\n", encoding="utf-8")
            authority_path = root / "analysis" / "FORMAT_AUTHORITY.json"
            authority = json.loads(authority_path.read_text(encoding="utf-8"))
            authority["user_response"] = ""
            authority["template"] = None
            authority["committee_rules"] = [{"path": "inputs/committee-rules.txt"}]
            authority_path.write_text(json.dumps(authority, ensure_ascii=False), encoding="utf-8")
            checks = {item["name"]: item for item in run_stage(root, "writing")}
            self.assertTrue(checks["user-confirmed format authority exists before writing"]["passed"])

    def test_template_string_evidence_satisfies_format_authority(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            template = root / "inputs" / "template.tex"
            template.write_text("\\documentclass{article}\n", encoding="utf-8")
            authority_path = root / "analysis" / "FORMAT_AUTHORITY.json"
            authority = json.loads(authority_path.read_text(encoding="utf-8"))
            authority["user_response"] = ""
            authority["template"] = "inputs/template.tex"
            authority_path.write_text(json.dumps(authority, ensure_ascii=False), encoding="utf-8")
            checks = {item["name"]: item for item in run_stage(root, "writing")}
            self.assertTrue(checks["user-confirmed format authority exists before writing"]["passed"])

    def test_unrequested_toc_and_forced_body_breaks_fail_layout_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            (root / "analysis" / "COMPETITION_REQUIREMENTS.json").write_text(
                json.dumps({"schema_version": 2, "requirements": []}), encoding="utf-8"
            )
            (root / "paper" / "main.tex").write_text(
                "\\documentclass{article}\n\\begin{document}\n"
                "\\tableofcontents\n\\pagenumbering{arabic}\n"
                "\\input{sections/intro}\n\\clearpage\n\\input{sections/model}\n"
                "\\clearpage\n\\bibliography{references}\n\\end{document}\n",
                encoding="utf-8",
            )
            checks = {item["name"]: item for item in _layout_policy_checks(root)}
            self.assertFalse(checks["table of contents follows supplied rules"]["passed"])
            self.assertFalse(checks["body uses continuous layout without page padding"]["passed"])
            self.assertEqual(
                checks["body uses continuous layout without page padding"]["detail"]["forced_body_breaks"], 2
            )

    def test_explicit_toc_rule_and_one_body_boundary_break_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            (root / "analysis" / "COMPETITION_REQUIREMENTS.json").write_text(
                json.dumps(
                    {
                        "schema_version": 2,
                        "requirements": [
                            {
                                "field": "table_of_contents",
                                "status": "confirmed",
                                "note": "The supplied rules require a table of contents.",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (root / "paper" / "main.tex").write_text(
                "\\documentclass{article}\n\\begin{document}\n"
                "\\tableofcontents\n\\pagenumbering{arabic}\n"
                "\\input{sections/intro}\n\\clearpage\n"
                "\\bibliography{references}\n\\end{document}\n",
                encoding="utf-8",
            )
            checks = {item["name"]: item for item in _layout_policy_checks(root)}
            self.assertTrue(checks["table of contents follows supplied rules"]["passed"])
            self.assertTrue(checks["body uses continuous layout without page padding"]["passed"])

    def test_required_abstract_reference_and_appendix_breaks_are_not_body_padding(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            (root / "analysis" / "COMPETITION_REQUIREMENTS.json").write_text(
                json.dumps({"schema_version": 2, "requirements": []}), encoding="utf-8"
            )
            (root / "paper" / "sections" / "appendix.tex").write_text(
                "\\clearpage\n\\section{Appendix}\nCode listing.\n", encoding="utf-8"
            )
            (root / "paper" / "main.tex").write_text(
                "\\documentclass{article}\n\\begin{document}\n"
                "\\pagenumbering{arabic}\n"
                "\\begin{abstract}\nSummary.\n\\end{abstract}\n\\clearpage\n"
                "\\input{sections/intro}\n\\clearpage\n"
                "\\bibliography{references}\n\\clearpage\n\\appendix\n"
                "\\input{sections/appendix}\n\\end{document}\n",
                encoding="utf-8",
            )
            checks = {item["name"]: item for item in _layout_policy_checks(root)}
            self.assertTrue(checks["body uses continuous layout without page padding"]["passed"])
            self.assertEqual(
                checks["body uses continuous layout without page padding"]["detail"]["forced_body_breaks"], 1
            )

    def test_initializer_creates_resumable_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            result = subprocess.run(
                [
                    sys.executable,
                    str(INIT),
                    "--root",
                    str(root),
                    "--title",
                    "Test Project",
                    "--gate-profile",
                    "legacy",
                ],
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
                [
                    sys.executable,
                    str(INIT),
                    "--root",
                    str(root),
                    "--title",
                    "Test Project",
                    "--gate-profile",
                    "legacy",
                ],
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
                [
                    sys.executable,
                    str(INIT),
                    "--root",
                    str(root),
                    "--title",
                    "Test Project",
                    "--gate-profile",
                    "legacy",
                ],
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

    def test_no_citations_require_explicit_not_applicable_declaration(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            result = subprocess.run(
                [sys.executable, str(WORKFLOW), "--root", str(root), "--stage", "writing"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            report = json.loads((root / "audit" / "WORKFLOW_CHECK.json").read_text(encoding="utf-8"))
            names = [item["name"] for item in report["checks"]]
            self.assertIn("literature verification declaration is explicit", names)
            self.assertNotIn("strict literature audit passed", names)

    def test_allow_no_literature_is_reported_as_not_applicable(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            result = subprocess.run(
                [
                    sys.executable,
                    str(WORKFLOW),
                    "--root",
                    str(root),
                    "--stage",
                    "writing",
                    "--allow-no-literature",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads((root / "audit" / "WORKFLOW_CHECK.json").read_text(encoding="utf-8"))
            checks = report["checks"]
            self.assertGreaterEqual(report["summary"]["not_applicable"], 1)
            self.assertTrue(
                any(
                    item.get("status") == "not_applicable"
                    and "literature verification not applicable" in item["name"]
                    for item in checks
                )
            )
            self.assertFalse(any(item["name"] == "strict literature audit passed" for item in checks))

    def test_allow_no_literature_does_not_waive_cited_source_audit(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            main_tex = root / "paper" / "main.tex"
            main_tex.write_text(main_tex.read_text(encoding="utf-8") + "\n\\cite{missing2026}\n", encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(WORKFLOW),
                    "--root",
                    str(root),
                    "--stage",
                    "writing",
                    "--allow-no-literature",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            report = json.loads((root / "audit" / "WORKFLOW_CHECK.json").read_text(encoding="utf-8"))
            failed = {item["name"] for item in report["checks"] if not item.get("passed")}
            self.assertIn("referenced paper has BibTeX source", failed)
            self.assertIn("strict literature audit passed", failed)

    def test_abstract_requires_emphasis_on_a_decisive_result_or_formula(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            abstract = root / "paper" / "sections" / "abstract.tex"
            abstract.write_text("摘要\n年度费用为12345.67元，较基线节约789.01元。\n", encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(WORKFLOW),
                    "--root",
                    str(root),
                    "--stage",
                    "writing",
                    "--allow-no-literature",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            report = json.loads((root / "audit" / "WORKFLOW_CHECK.json").read_text(encoding="utf-8"))
            failed = {item["name"] for item in report["checks"] if not item.get("passed")}
            self.assertIn("abstract highlights a decisive result or key formula", failed)

    def test_abstract_bold_result_passes_emphasis_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            abstract = root / "paper" / "sections" / "abstract.tex"
            abstract.write_text(
                "摘要\n年度费用为\\textbf{12345.67元}，较基线节约789.01元。\n",
                encoding="utf-8",
            )
            sections = root / "paper" / "sections"
            (sections / "model.tex").write_text(
                "\\section{Model}\nThe \\textbf{state transition} is decisive.\n",
                encoding="utf-8",
            )
            (sections / "results.tex").write_text(
                "\\section{Results}\nThe plan saves \\textbf{789.01 yuan}.\n",
                encoding="utf-8",
            )
            (sections / "evaluation.tex").write_text(
                "\\section{Evaluation}\nThe result holds under the \\textbf{stated boundary}.\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(WORKFLOW),
                    "--root",
                    str(root),
                    "--stage",
                    "writing",
                    "--allow-no-literature",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads((root / "audit" / "WORKFLOW_CHECK.json").read_text(encoding="utf-8"))
            self.assertTrue(
                any(
                    item["name"] == "abstract highlights a decisive result or key formula"
                    and item.get("passed") is True
                    for item in report["checks"]
                )
            )

    def test_bold_abstract_without_body_emphasis_still_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            abstract = root / "paper" / "sections" / "abstract.tex"
            abstract.write_text(
                "摘要\n年度费用为\\textbf{12345.67元}，较基线节约789.01元。\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(WORKFLOW),
                    "--root",
                    str(root),
                    "--stage",
                    "writing",
                    "--allow-no-literature",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            report = json.loads((root / "audit" / "WORKFLOW_CHECK.json").read_text(encoding="utf-8"))
            failed = {item["name"] for item in report["checks"] if not item.get("passed")}
            self.assertIn("paper body emphasis marks decisive evidence", failed)

    def test_each_present_argument_role_requires_emphasis(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            sections = root / "paper" / "sections"
            (sections / "abstract.tex").write_text(
                "摘要\n年度费用为\\textbf{12345.67元}。\n",
                encoding="utf-8",
            )
            (sections / "model.tex").write_text(
                "\\section{Model}\nThe \\textbf{state transition} is decisive.\n",
                encoding="utf-8",
            )
            (sections / "results.tex").write_text(
                "\\section{Results}\nThe plan saves \\textbf{789.01 yuan}.\n",
                encoding="utf-8",
            )
            (sections / "evaluation.tex").write_text(
                "\\section{Evaluation}\nThe boundary is stated without visual emphasis.\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(WORKFLOW),
                    "--root",
                    str(root),
                    "--stage",
                    "writing",
                    "--allow-no-literature",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            report = json.loads((root / "audit" / "WORKFLOW_CHECK.json").read_text(encoding="utf-8"))
            check = next(
                item for item in report["checks"] if item["name"] == "paper emphasis covers every substantive argument role"
            )
            self.assertFalse(check["passed"])
            self.assertEqual(check["detail"]["missing_roles"], ["evaluation"])

    def test_abstract_emphasis_prohibition_is_respected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self._initialize(root)
            abstract = root / "paper" / "sections" / "abstract.tex"
            abstract.write_text(
                "% abstract-emphasis: prohibited\n摘要\n年度费用为12345.67元，较基线节约789.01元。\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(WORKFLOW),
                    "--root",
                    str(root),
                    "--stage",
                    "writing",
                    "--allow-no-literature",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads((root / "audit" / "WORKFLOW_CHECK.json").read_text(encoding="utf-8"))
            self.assertTrue(
                any(
                    item["name"] == "paper emphasis follows the supplied prohibition"
                    and item.get("status") == "not_applicable"
                    for item in report["checks"]
                )
            )


if __name__ == "__main__":
    unittest.main()

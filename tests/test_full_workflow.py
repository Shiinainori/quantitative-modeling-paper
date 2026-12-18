from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
INIT = SKILL_ROOT / "scripts" / "init_project.py"
WORKFLOW = SKILL_ROOT / "scripts" / "workflow_check.py"
GATE_CHECK = SKILL_ROOT / "scripts" / "gate_check.py"


def input_binding(root: Path, relative: str) -> dict[str, str]:
    path = root / relative
    return {"path": relative, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def write_pass_verdict(root: Path, gate: str, domain: str, inputs: list[str]) -> None:
    path = root / "audit" / "verdicts" / f"{gate}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    verdict = {
        "schema_version": 1,
        "gate": gate,
        "domain": domain,
        "round": 1,
        "mode": "full",
        "status": "pass",
        "scope": [f"{gate}:fixture"],
        "inputs": [input_binding(root, item) for item in inputs],
        "checks": [{"id": f"{gate.upper()}-01", "status": "pass", "evidence": [inputs[0]]}],
        "issues": [],
        "advisories": [],
    }
    path.write_text(json.dumps(verdict, ensure_ascii=False, indent=2), encoding="utf-8")


class FullWorkflowTests(unittest.TestCase):
    def test_complete_fixture_passes_all_structural_gates(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            subprocess.run(
                [sys.executable, str(INIT), "--root", str(root), "--title", "Complete Fixture"],
                check=True,
                capture_output=True,
                text=True,
            )

            preflight_path = root / "analysis" / "EXECUTION_PREFLIGHT.json"
            preflight = json.loads(preflight_path.read_text(encoding="utf-8"))
            for item in preflight["required_items"]:
                item["status"] = "provided"
                item["evidence"] = [
                    "30 pages, hard cap, tolerance 2 pages"
                    if item["id"] == "paper_page_target"
                    else "fixture user confirmed the required input"
                ]
            preflight.update(
                {
                    "status": "ready",
                    "assistant_prompted_user": True,
                    "user_answered": True,
                    "user_response": "Fixture user supplied every mandatory preflight item.",
                    "missing_required": [],
                }
            )
            preflight_path.write_text(json.dumps(preflight, ensure_ascii=False), encoding="utf-8")

            authority_path = root / "analysis" / "FORMAT_AUTHORITY.json"
            authority = json.loads(authority_path.read_text(encoding="utf-8"))
            authority.update(
                {
                    "status": "confirmed",
                    "confirmed_by": "user",
                    "user_response": "Fixture user confirmed continuous body layout, no TOC, A4 paper.",
                }
            )
            authority_path.write_text(json.dumps(authority, ensure_ascii=False), encoding="utf-8")

            sources = json.loads((root / "inputs" / "SOURCES.json").read_text(encoding="utf-8"))
            sources["sources"] = [{"path": "inputs/problem.txt", "kind": "problem", "sha256": "fixture"}]
            (root / "inputs" / "SOURCES.json").write_text(json.dumps(sources), encoding="utf-8")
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
                                "falsifiable_check": "residual <= tolerance",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            (root / "model" / "MODELING_REPORT.md").write_text(
                "# Modeling Report\n"
                "## Assumptions\n"
                "## Notation and units\n"
                "## Model for Q1\n"
                "## Validation\n"
                "## Limitations\n",
                encoding="utf-8",
            )
            (root / "work" / "MATH_WORKLOG.md").write_text(
                "# Math Worklog\n\n"
                "## MW-001 | Q1 | cylindrical diffusion operator\n"
                "- equation: dC/dt = (1/s) d/ds (s D dC/ds)\n"
                "- discretization: cell-centered FVM, implicit Euler\n"
                "- code: n/a\n"
                "- intermediate: flux factor s_{i+1/2} applied at every face\n"
                "- check: mass balance closes to 1e-8 over 200 steps\n"
                "- status: verified\n"
                "- revision:\n",
                encoding="utf-8",
            )
            (root / "model" / "MODEL_CONTRACT.json").write_text(
                json.dumps({"schema_version": 1, "questions": [{"id": "Q1"}]}),
                encoding="utf-8",
            )

            (root / "code" / "main.py").write_text("print('fixture')\n", encoding="utf-8")
            (root / "RESULTS.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "run": {"status": "success"},
                        "questions": {"Q1": {"status": "success", "metrics": {}}},
                    }
                ),
                encoding="utf-8",
            )
            (root / "RESULTS.md").write_text("# Results\nQ1 passed.\n", encoding="utf-8")
            (root / "audit" / "CAPABILITY_AUDIT.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "capabilities": [
                            {"id": "Q1-C1", "required": True, "status": "pass", "evidence": []}
                        ],
                    }
                ),
                encoding="utf-8",
            )

            figure_file = root / "figures" / "fig_q1.pdf"
            figure_file.write_text("%PDF-1.4\nfixture figure\n", encoding="utf-8")
            figure_source = root / "figures" / "make_q1.py"
            figure_source.write_text("print('figure')\n", encoding="utf-8")
            (root / "figures" / "FIGURES.json").write_text(
                json.dumps(
                    {
                        "schema_version": 2,
                        "figures": [
                            {
                                "id": "fig_q1",
                                "kind": "data",
                                "file": "figures/fig_q1.pdf",
                                "source": "figures/make_q1.py",
                                "data": ["RESULTS.json#/questions/Q1"],
                                "purpose": "show Q1 evidence",
                                "output_kind": "vector",
                                "palette_profile": "competition-safe",
                                "redundant_encoding": ["line_style", "marker"],
                                "argument_role": "main_result",
                                "chart_type": "line",
                                "supported_claim": "Q1 result supports the model comparison.",
                                "manuscript_section": "sec:q1-results",
                                "comparison": "model versus baseline",
                                "data_keys": ["RESULTS.json#/questions/Q1"],
                                "tool": "matplotlib",
                                "visual_checks": [
                                    "grayscale",
                                    "contrast",
                                    "font_size",
                                    "clipping",
                                    "source_data",
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (root / "figures" / "FIGURE_REPORT.md").write_text(
                "# Figure Report\nRendered and inspected.\n",
                encoding="utf-8",
            )

            raw = b'{"message":{"title":["A Verified Source"]}}'
            raw_dir = root / "references" / "raw"
            raw_dir.mkdir(parents=True, exist_ok=True)
            (raw_dir / "source.raw").write_bytes(raw)
            ledger_row = {
                "record_id": "crossref:10.5555/fixture",
                "provider": "crossref",
                "provider_id": "10.5555/fixture",
                "query": "fixture",
                "retrieved_at": "2026-01-01T00:00:00Z",
                "title": "A Verified Source",
                "doi": "10.5555/fixture",
                "raw_file": "raw/source.raw",
                "raw_sha256": hashlib.sha256(raw).hexdigest(),
            }
            (root / "references" / "literature.jsonl").write_text(
                json.dumps(ledger_row) + "\n",
                encoding="utf-8",
            )

            (root / "paper" / "main.tex").write_text(
                "\\documentclass{article}\n"
                "\\begin{document}\n"
                "\\section{问题重述}\n"
                "某干燥过程需要在给定风温与风速下反演含水率曲线，并据此确定干燥时间。\n"
                "已知初始含水率、平衡含水率与扩散系数，要求给出时间与终点判断。\n"
                "\\section{模型假设}\n"
                "\\begin{itemize}\n"
                "\\item 物料内部温度均匀，干燥由内扩散控制。\n"
                "\\item 扩散系数在给定风温下为常数。\n"
                "\\item 物料为各向同性圆柱，忽略收缩与开裂。\n"
                "\\end{itemize}\n"
                "\\section{问题一：干燥曲线反演}\\label{sec:q1}\n"
                "\\subsection{模型建立}\n"
                "\\begin{equation}\n"
                "\\frac{\\partial C}{\\partial t}=\\frac{1}{s}\\frac{\\partial}{\\partial s}\\left(sD\\frac{\\partial C}{\\partial s}\\right)\n"
                "\\end{equation}\n"
                "\\input{sections/intro}\n"
                "\\section{模型检验}\n"
                "\\subsection{问题一}\n"
                "以网格加密与质量守恒检验问题一，21 与 41 节点结果相差 0.8\\%，见\\ref{sec:q1}。\n"
                "\\section{模型推广}\n"
                "状态方程与守恒检验可迁移到其他扩散控制问题，收缩与变系数需要重建。\n"
                "\\bibliographystyle{plain}\n"
                "\\bibliography{references}\n"
                "\\end{document}\n",
                encoding="utf-8",
            )
            (root / "paper" / "sections" / "intro.tex").write_text(
                "See~\\cite{source2026verified}.\n",
                encoding="utf-8",
            )
            (root / "paper" / "references.bib").write_text(
                "@article{source2026verified,\n"
                "  title={A Verified Source},\n"
                "  doi={10.5555/fixture},\n"
                "  year={2026}\n"
                "}\n",
                encoding="utf-8",
            )
            literature_audit = {
                "schema_version": 1,
                "generated_at": "2026-01-01T00:00:00Z",
                "passed": True,
                "mode": {"strict": True, "online": "required"},
                "problems": [],
                "warnings": [],
            }
            (root / "references" / "LITERATURE_AUDIT.json").write_text(
                json.dumps(literature_audit),
                encoding="utf-8",
            )

            (root / "paper" / "CLAIM_TRACE.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "claims": [
                            {
                                "id": "Q1-C1",
                                "claim_type": "numeric_result",
                                "paper_anchor": {"path": "paper/main.tex", "anchor": "sec:q1"},
                                "evidence": [
                                    {"path": "RESULTS.json", "anchor": "/questions/Q1/status"}
                                ],
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            (root / "paper" / "main.pdf").write_bytes(b"%PDF-1.4\nfixture paper\n%%EOF\n")
            (root / "paper" / "COMPILE_REPORT.md").write_text(
                "# Compile Report\nPASS\n",
                encoding="utf-8",
            )

            corpus = root / "references" / "local-corpus.md"
            corpus.write_text("A local benchmark corpus used for the fixture.\n", encoding="utf-8")
            pdf = root / "paper" / "main.pdf"
            similarity_audit = {
                "schema_version": 1,
                "kind": "local_text_similarity_screening",
                "local_only": True,
                "network_access": False,
                "external_service_called": False,
                "threshold_percent": 10,
                "threshold_source": "user_specified",
                "threshold_explicit": True,
                "candidate": str(pdf.resolve()),
                "reference_corpus": str(corpus.resolve()),
                "metrics": {
                    "external_similarity_percent": 0,
                    "max_source_similarity_percent": 0,
                    "internal_duplication_percent": 0,
                },
                "candidate_inventory": [
                    {"path": "main.pdf", "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()}
                ],
                "unreadable_reference_files": [],
                "limitations": ["Local corpus only; no external service was called."],
                "passed": True,
            }
            (root / "references" / "SIMILARITY_AUDIT.json").write_text(
                json.dumps(similarity_audit),
                encoding="utf-8",
            )

            write_pass_verdict(
                root,
                "mathproof",
                "Z3",
                [
                    "work/MATH_WORKLOG.md",
                    "paper/CLAIM_TRACE.json",
                    "model/MODEL_CONTRACT.json",
                    "RESULTS.json",
                    "paper/main.tex",
                ],
            )
            write_pass_verdict(
                root,
                "cross",
                "Z4",
                ["paper/CLAIM_TRACE.json", "figures/FIGURES.json", "paper/main.tex"],
            )
            write_pass_verdict(root, "rubric", "Z4", ["paper/main.tex"])
            write_pass_verdict(
                root,
                "repair",
                "Z4",
                [
                    "audit/verdicts/mathproof.json",
                    "audit/verdicts/cross.json",
                    "audit/verdicts/rubric.json",
                    "audit/REPAIR_LEDGER.jsonl",
                ],
            )
            write_pass_verdict(
                root,
                "format",
                "Z5",
                [
                    "analysis/FORMAT_AUTHORITY.json",
                    "analysis/COMPETITION_REQUIREMENTS.json",
                    "paper/main.tex",
                ],
            )
            write_pass_verdict(
                root,
                "verify",
                "Z5",
                ["paper/main.tex", "paper/main.pdf", "paper/COMPILE_REPORT.md"],
            )
            write_pass_verdict(
                root,
                "delivery",
                "Z5",
                [
                    "paper/main.pdf",
                    "references/SIMILARITY_AUDIT.json",
                    "audit/verdicts/verify.json",
                ],
            )

            gate_result = subprocess.run(
                [sys.executable, str(GATE_CHECK), "--root", str(root), "--gate", "all"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(gate_result.returncode, 0, gate_result.stdout + gate_result.stderr)

            result = subprocess.run(
                [sys.executable, str(WORKFLOW), "--root", str(root), "--stage", "all"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads((root / "audit" / "WORKFLOW_CHECK.json").read_text(encoding="utf-8"))
            self.assertTrue(report["passed"])
            self.assertEqual(report["summary"]["failed"], 0)


if __name__ == "__main__":
    unittest.main()

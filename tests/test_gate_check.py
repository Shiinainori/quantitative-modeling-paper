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
if str(SKILL_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from gate_check import (
    claim_trace_checks,
    gate_profile,
    gate_verdict_checks,
    ledger_checks,
    preflight_checks,
    repair_resolution_checks,
    validate_workspace,
)
from workflow_check import run_stage


def initialize(root: Path, profile: str = "integrated") -> None:
    subprocess.run(
        [
            sys.executable,
            str(INIT),
            "--root",
            str(root),
            "--title",
            "Gate Fixture",
            "--gate-profile",
            profile,
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def mark_preflight_ready(root: Path) -> None:
    path = root / "analysis" / "EXECUTION_PREFLIGHT.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for item in data["required_items"]:
        item["status"] = "provided"
        item["evidence"] = [
            "30 pages, hard cap, tolerance 2 pages"
            if item["id"] == "paper_page_target"
            else "fixture user input"
        ]
    data.update(
        {
            "status": "ready",
            "assistant_prompted_user": True,
            "user_answered": True,
            "user_response": "fixture user supplied all mandatory inputs",
            "missing_required": [],
        }
    )
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def bind(root: Path, relative: str) -> dict[str, str]:
    path = root / relative
    return {"path": relative, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def write_rubric_verdict(
    root: Path,
    *,
    status: str = "pass",
    issues: list[dict] | None = None,
    round_value: int = 1,
    mode: str = "full",
    previous_round: int | None = None,
) -> None:
    verdict = {
        "schema_version": 1,
        "gate": "rubric",
        "domain": "Z4",
        "round": round_value,
        "mode": mode,
        "status": status,
        "scope": ["rubric:fixture"],
        "inputs": [bind(root, "paper/main.tex")],
        "checks": [{"id": "R-01", "status": "pass" if status == "pass" else "fail", "evidence": ["paper/main.tex#fixture"]}],
        "issues": issues or [],
        "advisories": [],
    }
    if previous_round is not None:
        verdict["previous_round"] = previous_round
    if status == "blocked":
        verdict["blocked_reason"] = "fixture dependency unavailable"
    path = root / "audit" / "verdicts" / "rubric.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(verdict, ensure_ascii=False, indent=2), encoding="utf-8")


class GateCheckTests(unittest.TestCase):
    def test_integrated_workspace_blocks_until_preflight_is_ready(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            initialize(root)
            state = json.loads((root / "PROJECT_STATE.json").read_text(encoding="utf-8"))
            self.assertEqual(state["gate_profile"], "integrated")
            self.assertFalse(all(check["passed"] for check in preflight_checks(root)))
            checks = run_stage(root, "analysis")
            self.assertTrue(any("execution preflight" in item["name"] and not item["passed"] for item in checks))

            mark_preflight_ready(root)
            self.assertTrue(all(check["passed"] for check in preflight_checks(root)))

    def test_legacy_profile_is_recorded_without_forced_integrated_preflight(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            initialize(root, "legacy")
            self.assertEqual(gate_profile(root), "legacy")
            checks = run_stage(root, "figures")
            self.assertFalse(any("execution preflight" in item["name"] for item in checks))
            report = validate_workspace(root, "all")
            self.assertFalse(
                any("execution preflight" in item["name"] for item in report["checks"])
            )

    def test_unknown_gate_profile_cannot_silently_bypass_integrated_gates(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            initialize(root)
            state_path = root / "PROJECT_STATE.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["gate_profile"] = "typo"
            state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")

            self.assertEqual(gate_profile(root), "invalid")
            checks = run_stage(root, "analysis")
            self.assertEqual([item["name"] for item in checks], ["project gate profile is valid"])
            self.assertFalse(checks[0]["passed"])

    def test_preflight_rejects_blank_user_response_and_blank_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            initialize(root)
            mark_preflight_ready(root)
            path = root / "analysis" / "EXECUTION_PREFLIGHT.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["user_response"] = "   "
            data["required_items"][0]["evidence"] = ["  "]
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            checks = {item["name"]: item for item in preflight_checks(root)}
            self.assertFalse(checks["user answered or supplied the required preflight information"]["passed"])
            self.assertFalse(checks["execution preflight has no unresolved mandatory items"]["passed"])

    def test_preflight_requires_parsable_page_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            initialize(root)
            mark_preflight_ready(root)
            path = root / "analysis" / "EXECUTION_PREFLIGHT.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            page_item = next(item for item in data["required_items"] if item["id"] == "paper_page_target")
            page_item["evidence"] = ["the user will decide later"]
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            checks = {item["name"]: item for item in preflight_checks(root)}
            self.assertFalse(checks["execution preflight records a paper page target"]["passed"])
            self.assertFalse(all(check["passed"] for check in preflight_checks(root)))

    def test_preflight_accepts_explicit_no_page_cap(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            initialize(root)
            mark_preflight_ready(root)
            path = root / "analysis" / "EXECUTION_PREFLIGHT.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            page_item = next(item for item in data["required_items"] if item["id"] == "paper_page_target")
            page_item["status"] = "not_applicable"
            page_item["reason"] = "The competition sets no page cap."
            page_item["evidence"] = []
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            checks = {item["name"]: item for item in preflight_checks(root)}
            self.assertTrue(checks["execution preflight records a paper page target"]["passed"])

    def test_claim_trace_requires_resolvable_anchor_targets(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            initialize(root)
            (root / "paper" / "main.tex").write_text(
                "\\section{Question 1}\\label{sec:q1}\n",
                encoding="utf-8",
            )
            (root / "RESULTS.json").write_text(
                json.dumps({"questions": {"Q1": {"status": "success"}}}),
                encoding="utf-8",
            )
            claim = {
                "id": "Q1-C1",
                "claim_type": "numeric_result",
                "paper_anchor": {"path": "paper/main.tex", "anchor": "sec:q1"},
                "evidence": [{"path": "RESULTS.json", "anchor": "/questions/Q1/status"}],
            }
            trace_path = root / "paper" / "CLAIM_TRACE.json"
            trace_path.write_text(
                json.dumps({"schema_version": 1, "claims": [claim]}),
                encoding="utf-8",
            )
            self.assertTrue(all(check["passed"] for check in claim_trace_checks(root)))

            claim["paper_anchor"]["anchor"] = "sec:missing"
            trace_path.write_text(
                json.dumps({"schema_version": 1, "claims": [claim]}),
                encoding="utf-8",
            )
            checks = {item["name"]: item for item in claim_trace_checks(root)}
            self.assertFalse(checks["claim identifiers, types, and paper anchors are valid"]["passed"])

            claim["paper_anchor"]["anchor"] = "sec:q1"
            claim["evidence"][0]["anchor"] = "/questions/Q1/missing"
            trace_path.write_text(
                json.dumps({"schema_version": 1, "claims": [claim]}),
                encoding="utf-8",
            )
            checks = {item["name"]: item for item in claim_trace_checks(root)}
            self.assertFalse(checks["every claim has resolvable evidence anchors"]["passed"])

    def test_verdict_input_hash_is_invalidated_after_manuscript_change(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            initialize(root)
            (root / "paper" / "main.tex").write_text("fixture manuscript\n", encoding="utf-8")
            write_rubric_verdict(root)
            self.assertTrue(all(check["passed"] for check in gate_verdict_checks(root, "rubric")))

            (root / "paper" / "main.tex").write_text("changed manuscript\n", encoding="utf-8")
            checks = {item["name"]: item for item in gate_verdict_checks(root, "rubric")}
            self.assertFalse(checks["rubric verdict input hashes match current artifacts"]["passed"])
            self.assertFalse(checks["rubric verdict passed"]["passed"])

    def test_pass_verdict_rejects_open_blocking_issue(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            initialize(root)
            (root / "paper" / "main.tex").write_text("fixture manuscript\n", encoding="utf-8")
            write_rubric_verdict(
                root,
                issues=[
                    {
                        "id": "R-001",
                        "severity": "blocking",
                        "finding": "unsupported claim",
                        "evidence": ["paper/main.tex#L1"],
                        "recheck": "verify after repair",
                        "disposition": "open",
                    }
                ],
            )
            checks = {item["name"]: item for item in gate_verdict_checks(root, "rubric")}
            self.assertFalse(checks["rubric verdict status agrees with its findings"]["passed"])
            self.assertFalse(checks["rubric verdict passed"]["passed"])

    def test_closed_blocking_issue_requires_matching_repair_ledger_entry(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            initialize(root)
            (root / "paper" / "main.tex").write_text("fixture manuscript\n", encoding="utf-8")
            issue = {
                "id": "R-001",
                "severity": "blocking",
                "finding": "unsupported claim",
                "evidence": ["paper/main.tex#L1"],
                "recheck": "rubric round 2",
                "disposition": "fixed",
                "resolution": {"entry_id": "FIX-1", "evidence": ["paper/main.tex#L1"]},
            }
            write_rubric_verdict(root, issues=[issue])
            self.assertTrue(all(check["passed"] for check in gate_verdict_checks(root, "rubric")))
            self.assertFalse(all(check["passed"] for check in repair_resolution_checks(root)))

            ledger_path = root / "audit" / "REPAIR_LEDGER.jsonl"
            ledger_path.write_text(
                json.dumps(
                    {
                        "entry_id": "FIX-1",
                        "issue_id": "R-001",
                        "gate": "rubric",
                        "disposition": "fixed",
                        "evidence": ["paper/main.tex#L1"],
                        "recheck": "rubric round 2",
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            self.assertTrue(all(check["passed"] for check in ledger_checks(root)))
            self.assertTrue(all(check["passed"] for check in repair_resolution_checks(root)))

            issue["resolution"]["entry_id"] = "FIX-2"
            write_rubric_verdict(root, issues=[issue])
            self.assertFalse(all(check["passed"] for check in repair_resolution_checks(root)))

    def test_incremental_verdict_requires_previous_round(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            initialize(root)
            (root / "paper" / "main.tex").write_text("fixture manuscript\n", encoding="utf-8")
            write_rubric_verdict(root, round_value=2, mode="incremental")
            checks = {item["name"]: item for item in gate_verdict_checks(root, "rubric")}
            self.assertFalse(checks["rubric verdict has a valid schema and round contract"]["passed"])

            write_rubric_verdict(root, round_value=2, mode="incremental", previous_round=1)
            checks = {item["name"]: item for item in gate_verdict_checks(root, "rubric")}
            self.assertTrue(checks["rubric verdict has a valid schema and round contract"]["passed"])


if __name__ == "__main__":
    unittest.main()

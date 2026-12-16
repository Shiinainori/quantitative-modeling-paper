from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "plagiarism_check.py"


def run_check(
    candidate: Path,
    references: Path,
    report: Path,
    *extra: str,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--candidate",
            str(candidate),
            "--references",
            str(references),
            "--report",
            str(report),
            *extra,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


class PlagiarismCheckTests(unittest.TestCase):
    def test_threshold_is_mandatory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate = root / "paper.md"
            references = root / "corpus.md"
            candidate.write_text("A candidate manuscript with enough searchable text.", encoding="utf-8")
            references.write_text("A separate reference corpus with unrelated technical content.", encoding="utf-8")
            result = run_check(candidate, references, root / "audit.json")
            self.assertEqual(result.returncode, 2)
            self.assertIn("--threshold-percent", result.stderr)
            self.assertFalse((root / "audit.json").exists())

    def test_copied_text_exceeding_user_threshold_fails(self) -> None:
        copied = (
            "The adaptive controller estimates the latent demand surface and updates every routing "
            "decision from the measured residual, while preserving the feasibility margin under "
            "uncertain travel times and capacity constraints."
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate = root / "paper.md"
            references = root / "corpus.md"
            report = root / "audit.json"
            candidate.write_text("# Main\n\n" + copied + "\n", encoding="utf-8")
            references.write_text("# Source\n\n" + copied + "\n", encoding="utf-8")
            result = run_check(candidate, references, report, "--threshold-percent", "10")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            audit = json.loads(report.read_text(encoding="utf-8"))
            self.assertFalse(audit["passed"])
            self.assertEqual(audit["threshold_source"], "user_specified")
            self.assertGreater(audit["metrics"]["external_similarity_percent"], 10)

    def test_independent_text_below_user_threshold_passes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate = root / "paper.md"
            references = root / "corpus.md"
            report = root / "audit.json"
            candidate.write_text(
                "Zephyr island uses sapphire buoys, lunar tide gauges, and a seven-stage calibration ritual.",
                encoding="utf-8",
            )
            references.write_text(
                "Quartz valley studies crimson logistics, volcanic warehouses, and eighteen unrelated shipping contracts.",
                encoding="utf-8",
            )
            result = run_check(candidate, references, report, "--threshold-percent", "20")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            audit = json.loads(report.read_text(encoding="utf-8"))
            self.assertTrue(audit["passed"])
            self.assertLessEqual(audit["metrics"]["external_similarity_percent"], 20)

    def test_internal_duplicate_is_reported_without_using_external_threshold(self) -> None:
        repeated = (
            "The validation protocol compares the calibrated estimate against a held-out reference "
            "series, reports the maximum residual, and records the parameter range where the conclusion remains stable."
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate = root / "paper.md"
            references = root / "corpus.md"
            report = root / "audit.json"
            candidate.write_text(repeated + "\n\n" + repeated + "\n", encoding="utf-8")
            references.write_text(
                "A completely separate reference about cobalt turbines and glacier telemetry.",
                encoding="utf-8",
            )
            result = run_check(candidate, references, report, "--threshold-percent", "100")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            audit = json.loads(report.read_text(encoding="utf-8"))
            self.assertGreater(audit["metrics"]["internal_duplication_percent"], 0)
            self.assertTrue(audit["internal_duplicates"])

    def test_references_and_appendix_are_excluded_by_default(self) -> None:
        body = "The main body derives a distinct ecosystem model with amber rainfall sensors and numbered verification runs."
        ref_text = (
            "Reference section copied text about distributed calibration of optical sediment probes and "
            "multi-stage uncertainty propagation in shallow reservoirs."
        )
        appendix_text = (
            "Appendix copied text about recursive queue experiments, warehouse scheduling traces, and "
            "diagnostic plots for every rejected candidate route."
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate = root / "paper.md"
            references = root / "corpus.md"
            default_report = root / "default.json"
            included_report = root / "included.json"
            candidate.write_text(
                "# Main\n\n" + body + "\n\n# References\n\n" + ref_text + "\n\n# Appendix\n\n" + appendix_text + "\n",
                encoding="utf-8",
            )
            references.write_text(ref_text + "\n\n" + appendix_text + "\n", encoding="utf-8")

            default_result = run_check(candidate, references, default_report, "--threshold-percent", "0")
            self.assertEqual(default_result.returncode, 0, default_result.stdout + default_result.stderr)
            default_audit = json.loads(default_report.read_text(encoding="utf-8"))
            self.assertEqual(default_audit["metrics"]["external_similarity_percent"], 0)
            self.assertGreater(default_audit["scope"]["excluded_char_counts"]["references_chars"], 0)
            self.assertGreater(default_audit["scope"]["excluded_char_counts"]["appendix_chars"], 0)

            included_result = run_check(
                candidate,
                references,
                included_report,
                "--threshold-percent",
                "0",
                "--include-references",
                "--include-appendix",
            )
            self.assertEqual(included_result.returncode, 1, included_result.stdout + included_result.stderr)

    def test_report_declares_local_scope_and_not_official_service(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate = root / "paper.md"
            references = root / "corpus.md"
            report = root / "audit.json"
            candidate.write_text("Unique manuscript text about teal arithmetic and cloudless calibration runs.", encoding="utf-8")
            references.write_text("Unrelated source text about copper topology and winter navigation trials.", encoding="utf-8")
            result = run_check(candidate, references, report, "--threshold-percent", "5")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            audit = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(audit["kind"], "local_text_similarity_screening")
            self.assertTrue(audit["local_only"])
            self.assertFalse(audit["network_access"])
            self.assertFalse(audit["external_service_called"])
            self.assertTrue(any("official" in warning.lower() for warning in audit["warnings"]))
            self.assertTrue(audit["limitations"])

    def test_script_has_no_external_network_client(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8").lower()
        for forbidden in (
            "import requests",
            "from requests",
            "import urllib",
            "from urllib",
            "import httpx",
            "import aiohttp",
            "import http.client",
            "urlopen(",
            "socket.socket",
        ):
            self.assertNotIn(forbidden, source)

    def test_unreadable_reference_file_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            corpus = root / "corpus"
            corpus.mkdir()
            candidate = root / "paper.md"
            report = root / "audit.json"
            candidate.write_text("Unique manuscript text about turquoise routing and lunar calibration.", encoding="utf-8")
            (corpus / "readable.md").write_text(
                "Separate reference text about crimson storage and volcanic scheduling experiments.",
                encoding="utf-8",
            )
            (corpus / "empty.md").write_text("", encoding="utf-8")
            result = run_check(candidate, corpus, report, "--threshold-percent", "10")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            audit = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(audit["unreadable_reference_files"], ["empty.md"])
            self.assertTrue(any("no screenable text" in warning for warning in audit["warnings"]))


if __name__ == "__main__":
    unittest.main()

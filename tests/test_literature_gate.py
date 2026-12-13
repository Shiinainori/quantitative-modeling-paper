from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "literature_gate.py"
SCRIPTS = SKILL_ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from literature_gate import DEFAULT_USER_AGENT, configured_user_agent


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def make_ledger(root: Path) -> tuple[Path, dict]:
    raw_dir = root / "references" / "raw"
    raw_dir.mkdir(parents=True)
    raw_path = raw_dir / "crossref.raw"
    raw_bytes = b'{"message":{"title":["Attention Is All You Need"]}}'
    raw_path.write_bytes(raw_bytes)
    record = {
        "record_id": "crossref:10.5555/attention",
        "provider": "crossref",
        "provider_id": "10.5555/attention",
        "query": "attention is all you need",
        "retrieved_at": "2026-01-01T00:00:00Z",
        "status": "provider_record",
        "title": "Attention Is All You Need",
        "authors": ["Ashish Vaswani"],
        "year": 2017,
        "venue": "NeurIPS",
        "doi": "10.5555/attention",
        "url": "https://example.invalid/attention",
        "raw_file": "raw/crossref.raw",
        "raw_sha256": hashlib.sha256(raw_bytes).hexdigest(),
    }
    ledger = root / "references" / "literature.jsonl"
    write_jsonl(ledger, [record])
    return ledger, record


def write_claims(root: Path, claim_text: str, citation_key: str = "vaswani2017attention") -> Path:
    path = root / "references" / "CITATION_CLAIMS.jsonl"
    write_jsonl(
        path,
        [
            {
                "claim_id": "claim-1",
                "citation_key": citation_key,
                "claim_text": claim_text,
                "locator": "metadata title and DOI record",
                "source_scope": "metadata",
                "support_note": "The provider title supports the narrow method-context statement.",
                "status": "supported_metadata_only",
            }
        ],
    )
    return path


class LiteratureGateTests(unittest.TestCase):
    def test_user_agent_is_neutral_and_configurable(self) -> None:
        self.assertEqual(configured_user_agent(""), DEFAULT_USER_AGENT)
        self.assertEqual(
            configured_user_agent("quantitative-modeling-paper-test/1.0"),
            "quantitative-modeling-paper-test/1.0",
        )

    def test_strict_offline_audit_accepts_verified_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ledger, _ = make_ledger(root)
            paper = root / "paper"
            (paper / "sections").mkdir(parents=True)
            (paper / "main.tex").write_text("\\input{sections/intro}\n", encoding="utf-8")
            (paper / "sections" / "intro.tex").write_text(
                "Prior work is relevant~\\cite{vaswani2017attention}.\n",
                encoding="utf-8",
            )
            bib = paper / "references.bib"
            bib.write_text(
                "@article{vaswani2017attention,\n"
                "  title={Attention Is All You Need},\n"
                "  author={Vaswani, Ashish},\n"
                "  year={2017},\n"
                "  doi={10.5555/attention}\n"
                "}\n",
                encoding="utf-8",
            )
            report = root / "references" / "LITERATURE_AUDIT.json"
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "audit",
                    "--ledger",
                    str(ledger),
                    "--bib",
                    str(bib),
                    "--paper",
                    str(paper),
                    "--report",
                    str(report),
                    "--online",
                    "off",
                    "--strict",
                    "--allow-missing-claims",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(json.loads(report.read_text(encoding="utf-8"))["passed"])

    def test_title_mismatch_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ledger, _ = make_ledger(root)
            paper = root / "paper"
            (paper / "sections").mkdir(parents=True)
            (paper / "main.tex").write_text("\\input{sections/intro}\n", encoding="utf-8")
            (paper / "sections" / "intro.tex").write_text(
                "Claim~\\cite{fake2025}.\n",
                encoding="utf-8",
            )
            bib = paper / "references.bib"
            bib.write_text(
                "@article{fake2025,\n"
                "  title={A Completely Imaginary Quantum Model},\n"
                "  year={2025}\n"
                "}\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "audit",
                    "--ledger",
                    str(ledger),
                    "--bib",
                    str(bib),
                    "--paper",
                    str(paper),
                    "--online",
                    "off",
                    "--strict",
                    "--allow-missing-claims",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("no trusted ledger record matches title", result.stdout)

    def test_missing_raw_evidence_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ledger, record = make_ledger(root)
            (root / "references" / record["raw_file"]).unlink()
            paper = root / "paper"
            (paper / "sections").mkdir(parents=True)
            (paper / "main.tex").write_text("\\cite{vaswani2017attention}\n", encoding="utf-8")
            bib = paper / "references.bib"
            bib.write_text(
                "@article{vaswani2017attention,"
                " title={Attention Is All You Need},"
                " doi={10.5555/attention}}\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "audit",
                    "--ledger",
                    str(ledger),
                    "--bib",
                    str(bib),
                    "--paper",
                    str(paper),
                    "--online",
                    "off",
                    "--strict",
                    "--allow-missing-claims",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("raw evidence missing", result.stdout)

    def test_manual_bibliography_can_match_a_verified_record(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ledger, _ = make_ledger(root)
            paper = root / "paper"
            (paper / "sections").mkdir(parents=True)
            (paper / "main.tex").write_text(
                "\\input{sections/intro}\n"
                "\\begin{thebibliography}{9}\n"
                "\\bibitem{vaswani2017attention} Vaswani, A. Attention Is All You Need. 2017.\n"
                "\\end{thebibliography}\n",
                encoding="utf-8",
            )
            (paper / "sections" / "intro.tex").write_text(
                "Prior work~\\cite{vaswani2017attention}.\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "audit",
                    "--ledger",
                    str(ledger),
                    "--bib",
                    str(paper / "missing.bib"),
                    "--paper",
                    str(paper),
                    "--online",
                    "off",
                    "--strict",
                    "--allow-missing-claims",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_claim_ledger_links_cited_sentence_to_source_locator(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ledger, _ = make_ledger(root)
            paper = root / "paper"
            (paper / "sections").mkdir(parents=True)
            claim_text = "Prior work shows the method is relevant"
            (paper / "main.tex").write_text("\\input{sections/intro}\n", encoding="utf-8")
            (paper / "sections" / "intro.tex").write_text(
                claim_text + "~\\cite{vaswani2017attention}.\n", encoding="utf-8"
            )
            bib = paper / "references.bib"
            bib.write_text(
                "@article{vaswani2017attention,"
                " title={Attention Is All You Need},"
                " doi={10.5555/attention}}\n",
                encoding="utf-8",
            )
            write_claims(root, claim_text)
            report = root / "references" / "LITERATURE_AUDIT.json"
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "audit",
                    "--ledger",
                    str(ledger),
                    "--bib",
                    str(bib),
                    "--paper",
                    str(paper),
                    "--report",
                    str(report),
                    "--online",
                    "off",
                    "--strict",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            audit = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(audit["summary"]["verified_claims"], 1)

    def test_strict_audit_blocks_missing_claim_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ledger, _ = make_ledger(root)
            paper = root / "paper"
            (paper / "sections").mkdir(parents=True)
            (paper / "main.tex").write_text("\\cite{vaswani2017attention}\n", encoding="utf-8")
            bib = paper / "references.bib"
            bib.write_text(
                "@article{vaswani2017attention,"
                " title={Attention Is All You Need},"
                " doi={10.5555/attention}}\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "audit",
                    "--ledger",
                    str(ledger),
                    "--bib",
                    str(bib),
                    "--paper",
                    str(paper),
                    "--online",
                    "off",
                    "--strict",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("citation claim ledger is missing", result.stdout)

    def test_claim_text_must_occur_in_paper_sources(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ledger, _ = make_ledger(root)
            paper = root / "paper"
            (paper / "sections").mkdir(parents=True)
            (paper / "main.tex").write_text("\\cite{vaswani2017attention}\n", encoding="utf-8")
            bib = paper / "references.bib"
            bib.write_text(
                "@article{vaswani2017attention,"
                " title={Attention Is All You Need},"
                " doi={10.5555/attention}}\n",
                encoding="utf-8",
            )
            write_claims(root, "This sentence was never written in the paper")
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "audit",
                    "--ledger",
                    str(ledger),
                    "--bib",
                    str(bib),
                    "--paper",
                    str(paper),
                    "--online",
                    "off",
                    "--strict",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("claim_text does not occur in the paper sources", result.stdout)


if __name__ == "__main__":
    unittest.main()

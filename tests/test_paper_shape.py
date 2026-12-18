from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
if str(SKILL_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from workflow_check import _math_worklog_checks, _paper_shape_checks


COMPLIANT = """\\documentclass{article}
\\begin{document}
\\section{问题重述}
某干燥过程需要反演含水率曲线并确定干燥时间。
\\section{模型假设}
\\begin{itemize}
\\item 物料内部温度均匀。
\\item 扩散系数在给定风温下为常数。
\\end{itemize}
\\section{问题一：干燥曲线}
\\subsection{模型建立}
\\begin{equation}
\\frac{\\partial C}{\\partial t}=D\\nabla^2 C
\\end{equation}
\\section{模型检验}
\\subsection{问题一}
以网格加密检验，误差 0.8\\%，见表 \\ref{tab:q1}。
\\section{模型推广}
状态方程可迁移，变系数需要重建。
\\end{document}
"""


class PaperShapeTests(unittest.TestCase):
    def _write(self, root: Path, text: str) -> None:
        (root / "paper").mkdir(parents=True, exist_ok=True)
        (root / "paper" / "main.tex").write_text(text, encoding="utf-8")

    def _checks(self, text: str) -> dict[str, dict]:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self._write(root, text)
            return {item["name"]: item for item in _paper_shape_checks(root)}

    def test_compliant_shape_passes(self) -> None:
        checks = self._checks(COMPLIANT)
        for name in (
            "problem restatement is at most one page",
            "assumptions are a short bulleted list",
            "each question has its own model section",
            "paper body uses no bold emphasis",
            "paper ends with model validation then generalization",
        ):
            self.assertTrue(checks[name]["passed"], checks[name])

    def test_long_restatement_fails(self) -> None:
        long_text = COMPLIANT.replace(
            "某干燥过程需要反演含水率曲线并确定干燥时间。",
            "干燥过程需要反演含水率曲线并确定干燥时间。" * 200,
        )
        checks = self._checks(long_text)
        self.assertFalse(checks["problem restatement is at most one page"]["passed"])

    def test_body_bold_fails(self) -> None:
        checks = self._checks(
            COMPLIANT.replace("状态方程可迁移，变系数需要重建。", "\\textbf{状态方程可迁移，变系数需要重建。}")
        )
        self.assertFalse(checks["paper body uses no bold emphasis"]["passed"])

    def test_paragraph_assumptions_fail(self) -> None:
        text = COMPLIANT.replace(
            "\\begin{itemize}\n\\item 物料内部温度均匀。\n\\item 扩散系数在给定风温下为常数。\n\\end{itemize}",
            "物料内部温度均匀。扩散系数为常数。",
        )
        checks = self._checks(text)
        self.assertFalse(checks["assumptions are a short bulleted list"]["passed"])

    def test_generalization_must_be_last(self) -> None:
        text = COMPLIANT.replace(
            "\\end{document}",
            "\\section{模型评价}\n补充评价。\n\\end{document}",
        )
        checks = self._checks(text)
        self.assertFalse(checks["paper ends with model validation then generalization"]["passed"])

    def test_question_without_model_fails(self) -> None:
        text = COMPLIANT.replace(
            "\\subsection{模型建立}\n\\begin{equation}\n\\frac{\\partial C}{\\partial t}=D\\nabla^2 C\n\\end{equation}",
            "只有文字描述。",
        )
        checks = self._checks(text)
        self.assertFalse(checks["each question has its own model section"]["passed"])


class MathWorklogTests(unittest.TestCase):
    def _checks(self, text: str) -> dict[str, dict]:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "work").mkdir(parents=True, exist_ok=True)
            (root / "work" / "MATH_WORKLOG.md").write_text(text, encoding="utf-8")
            return {item["name"]: item for item in _math_worklog_checks(root)}

    def test_verified_entry_passes(self) -> None:
        checks = self._checks(
            "# Math Worklog\n\n"
            "## MW-001 | Q1 | diffusion\n"
            "- equation: dC/dt = D d2C/ds2\n"
            "- discretization: implicit Euler\n"
            "- code: n/a\n"
            "- intermediate: residual 1e-9\n"
            "- check: mass balance closes\n"
            "- status: verified\n"
            "- revision:\n"
        )
        self.assertTrue(checks["math worklog records derival steps with code anchors"]["passed"])
        self.assertTrue(checks["math worklog has at least one verified derivation"]["passed"])

    def test_suspect_entry_needs_revision(self) -> None:
        checks = self._checks(
            "# Math Worklog\n\n"
            "## MW-001 | Q1 | diffusion\n"
            "- equation: dC/dt = D d2C/ds2\n"
            "- discretization: implicit Euler\n"
            "- code: n/a\n"
            "- check: residual grows\n"
            "- status: suspect\n"
        )
        self.assertFalse(checks["math worklog records derival steps with code anchors"]["passed"])

    def test_missing_code_path_fails(self) -> None:
        checks = self._checks(
            "# Math Worklog\n\n"
            "## MW-001 | Q1 | diffusion\n"
            "- equation: dC/dt = D d2C/ds2\n"
            "- discretization: implicit Euler\n"
            "- code: code/missing.py:12\n"
            "- check: residual 1e-9\n"
            "- status: verified\n"
        )
        self.assertFalse(checks["math worklog records derival steps with code anchors"]["passed"])


if __name__ == "__main__":
    unittest.main()

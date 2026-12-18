from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
INIT = SKILL_ROOT / "scripts" / "init_project.py"
STYLE_TOOL = SKILL_ROOT / "scripts" / "figure_style.py"


def prepare_project(root: Path) -> None:
    subprocess.run(
        [sys.executable, str(INIT), "--root", str(root), "--title", "Style Fixture"],
        check=True,
        capture_output=True,
        text=True,
    )
    results_path = root / "RESULTS.json"
    results = json.loads(results_path.read_text(encoding="utf-8"))
    results["questions"]["Q1"] = {
        "proposed": [0.4, 0.3, 0.2],
        "baseline": [0.8, 0.7, 0.6],
    }
    results_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


def write_manifest(root: Path, **overrides) -> None:
    item = {
        "id": "fig_q1",
        "kind": "data",
        "file": "figures/fig_q1.pdf",
        "source": "figures/make_q1.py",
        "output_kind": "vector",
        "palette_profile": "competition-safe",
        "redundant_encoding": ["line_style", "marker"],
        "visual_checks": ["grayscale", "contrast", "font_size", "clipping", "source_data"],
        "argument_role": "main_result",
        "chart_type": "line",
        "supported_claim": "The proposed method lowers error against the baseline.",
        "manuscript_section": "sec:q1-results",
        "comparison": "proposed method versus baseline",
        "data_keys": ["RESULTS.json#/questions/Q1"],
        "tool": "matplotlib",
    }
    item.update(overrides)
    (root / "figures" / "FIGURES.json").write_text(
        json.dumps({"schema_version": 2, "figures": [item]}),
        encoding="utf-8",
    )


class FigureStyleTests(unittest.TestCase):
    def test_competition_safe_figure_passes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            prepare_project(root)
            (root / "figures" / "fig_q1.pdf").write_bytes(b"%PDF-1.4\nfixture\n")
            (root / "figures" / "make_q1.py").write_text(
                "import matplotlib.pyplot as plt\n"
                "plt.plot([0, 1], [0, 1], color='#0072B2', linestyle='--', marker='o')\n",
                encoding="utf-8",
            )
            write_manifest(root)
            result = subprocess.run(
                [sys.executable, str(STYLE_TOOL), "audit", "--root", str(root), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_undeclared_color_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            prepare_project(root)
            (root / "figures" / "fig_q1.pdf").write_bytes(b"%PDF-1.4\nfixture\n")
            (root / "figures" / "make_q1.py").write_text(
                "COLOR = '#FF00FF'\n",
                encoding="utf-8",
            )
            write_manifest(root)
            result = subprocess.run(
                [sys.executable, str(STYLE_TOOL), "audit", "--root", str(root), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("undeclared hex color", result.stdout)

    def test_schema_one_manifest_is_blocked_in_strict_mode(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            prepare_project(root)
            (root / "figures" / "fig_q1.pdf").write_bytes(b"%PDF-1.4\nfixture\n")
            (root / "figures" / "make_q1.py").write_text(
                "import matplotlib.pyplot as plt\n"
                "plt.plot([0, 1], [0, 1], color='#0072B2', linestyle='--', marker='o')\n",
                encoding="utf-8",
            )
            write_manifest(root)
            manifest_path = root / "figures" / "FIGURES.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["schema_version"] = 1
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(STYLE_TOOL), "audit", "--root", str(root), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("schema_version 2", result.stdout)

    def test_style_pass_does_not_hide_missing_argument_role(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            prepare_project(root)
            (root / "figures" / "fig_q1.pdf").write_bytes(b"%PDF-1.4\nfixture\n")
            (root / "figures" / "make_q1.py").write_text(
                "import matplotlib.pyplot as plt\n"
                "plt.plot([0, 1], [0, 1], color='#0072B2', linestyle='--', marker='o')\n",
                encoding="utf-8",
            )
            write_manifest(root, supported_claim="")
            result = subprocess.run(
                [sys.executable, str(STYLE_TOOL), "audit", "--root", str(root), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("supported_claim is too short", result.stdout)

    def test_gradient_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            prepare_project(root)
            (root / "figures" / "fig_q1.pdf").write_bytes(b"%PDF-1.4\nfixture\n")
            (root / "figures" / "make_q1.py").write_text(
                "STYLE = 'linear-gradient(#FFFFFF, #0072B2)'\n",
                encoding="utf-8",
            )
            write_manifest(root)
            result = subprocess.run(
                [sys.executable, str(STYLE_TOOL), "audit", "--root", str(root), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("gradient is forbidden", result.stdout)

    def test_raster_requires_justification_and_dpi(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            prepare_project(root)
            (root / "figures" / "fig_q1.pdf").write_bytes(b"%PDF-1.4\nfixture\n")
            (root / "figures" / "make_q1.py").write_text("print('ok')\n", encoding="utf-8")
            write_manifest(root, file="figures/fig_q1.png", output_kind="raster")
            (root / "figures" / "fig_q1.png").write_bytes(b"not-a-real-png")
            result = subprocess.run(
                [sys.executable, str(STYLE_TOOL), "audit", "--root", str(root), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("raster final figure needs a written justification", result.stdout)

    def test_contrast_command(self) -> None:
        result = subprocess.run(
            [sys.executable, str(STYLE_TOOL), "contrast", "#111827", "#FFFFFF"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.assertEqual(result.returncode, 0)
        self.assertGreater(float(result.stdout.strip().split(":", 1)[0]), 10)

    def test_generated_mplstyle_loads_without_matplotlib_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            prepare_project(root)
            style_result = subprocess.run(
                [sys.executable, str(STYLE_TOOL), "mplstyle", "--root", str(root)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(style_result.returncode, 0, style_result.stderr)
            style_file = root / "figures" / "competition.mplstyle"
            load_result = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    (
                        "import matplotlib; matplotlib.use('Agg'); "
                        "import matplotlib.pyplot as plt; "
                        f"plt.style.use(r'{style_file}'); "
                        "colors=plt.rcParams['axes.prop_cycle'].by_key()['color']; "
                        "print(colors); assert '#0072B2' in [str(c).upper() for c in colors]"
                    ),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(load_result.returncode, 0, load_result.stdout + load_result.stderr)
            self.assertNotIn("Bad value in file", load_result.stderr)

    def test_elegant_print_preset_passes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            prepare_project(root)
            preset_result = subprocess.run(
                [
                    sys.executable,
                    str(STYLE_TOOL),
                    "init",
                    "--root",
                    str(root),
                    "--preset",
                    "elegant-print",
                    "--force",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(preset_result.returncode, 0, preset_result.stderr)
            (root / "figures" / "fig_q1.pdf").write_bytes(b"%PDF-1.4\nfixture\n")
            (root / "figures" / "make_q1.py").write_text(
                "COLOR = '#4A86A6'\nSECOND = '#C76A2C'\n",
                encoding="utf-8",
            )
            write_manifest(root, palette_profile="elegant-print")
            result = subprocess.run(
                [sys.executable, str(STYLE_TOOL), "audit", "--root", str(root), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_modern_diagram_family_passes_with_monochrome_icons(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            prepare_project(root)
            subprocess.run(
                [
                    sys.executable,
                    str(STYLE_TOOL),
                    "init",
                    "--root",
                    str(root),
                    "--preset",
                    "competition-safe",
                    "--diagram",
                    "modern",
                    "--force",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            svg = root / "figures" / "fig_process.svg"
            svg.write_text(
                "<svg xmlns='http://www.w3.org/2000/svg'>"
                "<rect fill='#EDF0F7'/><path stroke='#435CA3' d='M0 0L10 10'/>"
                "<text fill='#111827'>Input</text></svg>",
                encoding="utf-8",
            )
            write_manifest(
                root,
                id="fig_process",
                kind="architecture",
                file="figures/fig_process.svg",
                source="figures/fig_process.svg",
                icon_style="monochrome_line",
                diagram_style="modern",
                redundant_encoding=["direct_label"],
                chart_type="architecture",
                argument_role="model_mechanism",
                diagram_layout="layered",
                layout_rationale="The process runs from data to equation to discretization to validation.",
                supported_claim="The process diagram states the model dependency order.",
                comparison="not applicable to the process topology",
                data_keys=["model/MODEL_CONTRACT.json"],
                tool="svg",
            )
            result = subprocess.run(
                [sys.executable, str(STYLE_TOOL), "audit", "--root", str(root), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_near_identical_series_colors_are_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            prepare_project(root)
            (root / "figures" / "fig_q1.pdf").write_bytes(b"%PDF-1.4\nfixture\n")
            (root / "figures" / "make_q1.py").write_text(
                "FIRST = '#0072B2'\nSECOND = '#0873B3'\n",
                encoding="utf-8",
            )
            write_manifest(root, series_colors=["#0072B2", "#0873B3"])
            result = subprocess.run(
                [sys.executable, str(STYLE_TOOL), "audit", "--root", str(root), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("too similar", result.stdout)

    def test_prose_visual_check_aliases_are_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            prepare_project(root)
            (root / "figures" / "fig_q1.pdf").write_bytes(b"%PDF-1.4\nfixture\n")
            (root / "figures" / "make_q1.py").write_text(
                "import matplotlib.pyplot as plt\n"
                "plt.plot([0, 1], [0, 1], color='#0072B2', linestyle='--', marker='o')\n",
                encoding="utf-8",
            )
            write_manifest(
                root,
                visual_checks=[
                    "grayscale",
                    "contrast",
                    "final_font_size",
                    "clipping",
                    "source_data_consistency",
                ],
            )
            result = subprocess.run(
                [sys.executable, str(STYLE_TOOL), "audit", "--root", str(root), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import diagram_kit as dk


class LayoutRuleTests(unittest.TestCase):
    def test_missing_and_unknown_layout(self):
        self.assertTrue(dk.validate_layout_record("", "problem_framing", "x" * 20))
        self.assertTrue(dk.validate_layout_record("cartoon", "problem_framing", "x" * 20))

    def test_short_rationale_rejected(self):
        problems = dk.validate_layout_record("swimlane", "problem_framing", "short")
        self.assertTrue(any("rationale" in item for item in problems))

    def test_problem_framing_rejects_bare_pipeline(self):
        problems = dk.validate_layout_record(
            "pipeline", "problem_framing", "four questions run in a single assembly line"
        )
        self.assertTrue(any("not allowed" in item for item in problems))

    def test_solution_convergence_requires_loop(self):
        problems = dk.validate_layout_record(
            "swimlane", "solution_convergence", "calibration and validation iterate to a residual"
        )
        self.assertTrue(any("does not fit" in item or "not allowed" in item for item in problems))
        self.assertEqual(
            dk.validate_layout_record(
                "loop", "solution_convergence", "calibration and validation iterate to a residual"
            ),
            [],
        )

    def test_valid_problem_framing_layouts(self):
        for layout in ("routing-tree", "swimlane", "hub-spoke"):
            self.assertEqual(
                dk.validate_layout_record(layout, "problem_framing", "one shared model, four scenarios"),
                [],
                layout,
            )


class ManifestDiagramTests(unittest.TestCase):
    def test_same_layout_for_every_diagram_is_rejected(self):
        manifest = {
            "figures": [
                {"id": "f1", "kind": "flow", "diagram_layout": "pipeline", "argument_role": "data_audit",
                 "layout_rationale": "preprocess then compute in order"},
                {"id": "f2", "kind": "flow", "diagram_layout": "pipeline", "argument_role": "data_audit",
                 "layout_rationale": "preprocess then compute in order"},
            ]
        }
        result = dk.validate_manifest_diagrams(manifest)
        self.assertTrue(any("same layout" in item for item in result["problems"]))

    def test_data_figures_are_ignored(self):
        manifest = {"figures": [{"id": "f1", "kind": "data", "chart_type": "line"}]}
        result = dk.validate_manifest_diagrams(manifest)
        self.assertEqual(result["diagrams"], [])


class TemplateDirTests(unittest.TestCase):
    def test_defaults_and_override_are_merged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            default_dir = root / "figures" / "diagram_templates"
            default_dir.mkdir(parents=True)
            (default_dir / "hub-spoke__core.png").write_bytes(b"x")
            extra = root / "my_templates"
            extra.mkdir()
            (extra / "swimlane_4q.svg").write_text("<svg/>", encoding="utf-8")
            dirs = dk.resolve_template_dirs(root, override=[str(extra)], skill_root=root / "skill")
            paths = {entry["source"]: entry for entry in dirs}
            self.assertTrue(paths["override"]["exists"])
            self.assertIn("swimlane_4q.svg", paths["override"]["templates"])
            self.assertTrue(paths["default"]["exists"])
            self.assertIn("hub-spoke__core.png", paths["default"]["templates"])

    def test_style_key_and_env_are_honoured(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            style_dir = root / "style_templates"
            style_dir.mkdir()
            (style_dir / "routing-tree.png").write_bytes(b"x")
            env_dir = root / "env_templates"
            env_dir.mkdir()
            style = {"diagram_templates": ["style_templates"]}
            old = os.environ.get(dk.ENV_TEMPLATE_DIRS)
            os.environ[dk.ENV_TEMPLATE_DIRS] = str(env_dir)
            try:
                dirs = dk.resolve_template_dirs(root, style=style, skill_root=root / "skill")
            finally:
                if old is None:
                    os.environ.pop(dk.ENV_TEMPLATE_DIRS, None)
                else:
                    os.environ[dk.ENV_TEMPLATE_DIRS] = old
            sources = [entry["source"] for entry in dirs]
            self.assertIn("env", sources)
            self.assertIn("style", sources)
            style_entry = next(entry for entry in dirs if entry["source"] == "style")
            self.assertTrue(style_entry["exists"])
            self.assertIn("routing-tree.png", style_entry["templates"])

    def test_name_inference(self):
        self.assertEqual(dk.infer_layout("hub-spoke__core.png"), "hub-spoke")
        self.assertEqual(dk.infer_layout("swimlane_4q.svg"), "swimlane")
        self.assertIsNone(dk.infer_layout("random_image.png"))


class SpecTests(unittest.TestCase):
    def _tree(self):
        return {
            "layout": "routing-tree",
            "nodes": [
                {"id": "s", "kind": "start", "label": "开始"},
                {"id": "m", "kind": "process", "label": "共用模型"},
                {"id": "d", "kind": "decision", "label": "是预热段"},
                {"id": "a", "kind": "process", "label": "Q1 分支"},
                {"id": "b", "kind": "process", "label": "Q2 分支"},
                {"id": "e", "kind": "end", "label": "结束"},
            ],
            "edges": [["s", "m"], ["m", "d"], ["d", "a"], ["d", "b"], ["a", "e"], ["b", "e"]],
        }

    def test_valid_tree_passes(self):
        self.assertEqual(dk.check_diagram_spec(self._tree()), [])

    def test_dangling_node_is_flagged(self):
        spec = self._tree()
        spec["nodes"].append({"id": "x", "kind": "process", "label": "孤立"})
        problems = dk.check_diagram_spec(spec)
        self.assertTrue(any("no incoming edge" in item for item in problems))

    def test_decision_needs_two_exits(self):
        spec = self._tree()
        spec["edges"] = [["s", "m"], ["m", "d"], ["d", "a"], ["a", "e"]]
        problems = dk.check_diagram_spec(spec)
        self.assertTrue(any("decision has" in item for item in problems))

    def test_cycle_requires_loop_layout(self):
        spec = self._tree()
        spec["edges"].append(["b", "m"])
        problems = dk.check_diagram_spec(spec)
        self.assertTrue(any("contains a cycle" in item for item in problems))

    def test_loop_layout_requires_cycle(self):
        spec = self._tree()
        spec["layout"] = "loop"
        problems = dk.check_diagram_spec(spec)
        self.assertTrue(any("must contain an explicit back edge" in item for item in problems))


class GeometryTests(unittest.TestCase):
    def _figure(self):
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.6))
        axes[0].plot([0, 1], [0, 1])
        axes[1].plot([0, 1], [1, 0])
        axes[1].set_ylabel("very long right panel label")
        axes[1].text(-0.35, 0.5, "intruding label", transform=axes[1].transAxes, fontsize=8)
        axes[0].text(0.5, 0.5, "overlapping annotation", transform=axes[0].transAxes, fontsize=8)
        axes[0].text(0.5, 0.5, "second overlapping annotation", transform=axes[0].transAxes, fontsize=8)
        return plt, fig

    def test_overlap_and_cross_panel_detected(self):
        plt, fig = self._figure()
        try:
            issues = dk.audit_figure(fig, "synthetic")
        finally:
            plt.close(fig)
        codes = {issue["code"] for issue in issues}
        self.assertIn("TEXT_OVERLAP", codes)
        self.assertIn("CROSS_PANEL", codes)

    def test_geometry_audit_hooks_module_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            code_dir = root / "code"
            code_dir.mkdir()
            (code_dir / "make_figures.py").write_text(
                "import matplotlib\n"
                "matplotlib.use('Agg')\n"
                "import matplotlib.pyplot as plt\n"
                "def save(fig, name):\n"
                "    fig.savefig(name + '.png')\n"
                "    plt.close(fig)\n"
                "def main():\n"
                "    fig, axes = plt.subplots(1, 2, figsize=(6, 2.5))\n"
                "    axes[0].plot([0, 1], [0, 1])\n"
                "    axes[1].plot([0, 1], [1, 0])\n"
                "    axes[0].text(0.5, 0.5, 'collision one', transform=axes[0].transAxes)\n"
                "    axes[0].text(0.5, 0.5, 'collision two', transform=axes[0].transAxes)\n"
                "    save(fig, 'demo')\n",
                encoding="utf-8",
            )
            result = dk.geometry_audit(root)
            self.assertNotIn("error", result)
            self.assertIn("demo", result["figures"])
            self.assertTrue(result["issues"])
            self.assertTrue(any(issue["code"] == "TEXT_OVERLAP" for issue in result["issues"]))


if __name__ == "__main__":
    unittest.main()

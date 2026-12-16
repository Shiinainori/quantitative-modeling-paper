from __future__ import annotations

import sys
import json
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from paper_structure import aggregate_profiles, audit_profile, plan_markdown, profile_paper


CORPUS_PAPER = """# Demonstration Paper

## 摘要
This paper compares a model with a baseline.

关键词：model

<!-- page-break -->
## 一、问题分析
Define the decision criterion and the failure mode.

<!-- page-break -->
## 二、模型假设
The simplification follows the supplied scale.

## 三、模型建立与求解
The model is discretized and solved.

图 1 主结果与基线比较

<!-- page-break -->
## 四、结果分析
The proposed method is lower than the baseline.

## 五、验证与灵敏度
Residual checks and parameter perturbations support the conclusion.

表 1 参数设置

<!-- page-break -->
## 六、模型评价
The scope is limited to the observed regime.

## 参考文献
[1] Verified source.

<!-- page-break -->
## 附录
Code listing.
"""


class PaperStructureTests(unittest.TestCase):
    def test_page_profile_finds_body_and_visual_captions(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "paper.md"
            path.write_text(CORPUS_PAPER, encoding="utf-8")
            profile = profile_paper(path, label="fixture")
        self.assertTrue(profile["page_aware"])
        self.assertEqual(profile["segments"]["body_start"], 2)
        self.assertEqual(profile["segments"]["body_end"], 4)
        self.assertEqual(profile["segments"]["body_pages"], 3)
        self.assertEqual(profile["figures"]["count"], 1)
        self.assertEqual(profile["tables"]["count"], 1)
        self.assertIn("validation", profile["role_pages"])

    def test_plan_uses_roles_without_fixing_chapter_names(self) -> None:
        markdown = plan_markdown("decision_under_uncertainty", 4, Path(__file__).resolve().parents[1] / "assets" / "PROBLEM_TYPE_CATALOG.json", None)
        self.assertIn("Question-to-Argument Map", markdown)
        self.assertIn("scientific assumptions and valid regime", markdown)
        self.assertIn("Q4", markdown)
        self.assertIn("not a formatting mandate", markdown)

    def test_aggregate_and_audit_do_not_turn_length_into_a_rule(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            paths = []
            for index, pages in enumerate((18, 24, 30), start=1):
                path = root / f"profile{index}.json"
                path.write_text(
                    '{"schema_version":1,"label":"p%d","path":"paper.pdf","pages_total":%d,'
                    '"segments":{"body_pages":%d},"figures":{"per_10_body_pages":2.0},'
                    '"tables":{"per_10_body_pages":1.0},"role_pages":{"model_formulation":[2]}}'
                    % (index, pages + 6, pages),
                    encoding="utf-8",
                )
                paths.append(path)
            benchmark = aggregate_profiles(paths, "resource_optimization_uncertainty")
            self.assertTrue(benchmark["not_a_formatting_rule"])
            audit = audit_profile(
                {
                    "segments": {"abstract_page": 1, "body_pages": 10},
                    "role_pages": {"problem_framing": [1], "model_formulation": [2]},
                    "figures": {"count": 0},
                    "tables": {"count": 1},
                    "question_coverage": {},
                },
                "resource_optimization_uncertainty",
            )
        self.assertEqual(audit["rule_boundary"].startswith("Only"), True)
        self.assertTrue(audit["missing_roles"])

    def test_supplied_page_limit_is_the_only_binding_length_rule(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            requirements = Path(temp) / "requirements.json"
            requirements.write_text(
                json.dumps(
                    {
                        "schema_version": 2,
                        "requirements": [
                            {
                                "field": "page_limit_value",
                                "evidence": ["30"],
                                "scope": "body",
                                "source_class": "official_current",
                                "source": "rules.md",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            audit = audit_profile(
                {
                    "segments": {"abstract_page": 1, "body_pages": 32, "pre_appendix_pages": 36},
                    "role_pages": {
                        "problem_framing": [2],
                        "assumptions_and_scope": [3],
                        "model_formulation": [4],
                        "solution_method": [5],
                        "validation": [6],
                        "results_and_mechanism": [7],
                        "limitations": [8],
                    },
                    "figures": {"count": 4},
                    "tables": {"count": 2},
                    "question_coverage": {"1": 2},
                },
                "mechanism_dynamic_geometry",
                requirements_path=requirements,
            )
        self.assertTrue(any("page limit exceeded" in item for item in audit["critical"]))
        self.assertEqual(audit["rule_checks"][0]["source_class"], "official_current")

    def test_supplied_cap_avoids_impossible_benchmark_maturity_floor(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            requirements = root / "requirements.json"
            requirements.write_text(
                json.dumps(
                    {
                        "schema_version": 2,
                        "requirements": [
                            {
                                "field": "page_limit_value",
                                "evidence": ["30"],
                                "scope": "body",
                                "source_class": "official_current",
                                "source": "rules.md",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            benchmark = root / "benchmark.json"
            benchmark.write_text(
                json.dumps(
                    {
                        "problem_types": {
                            "resource_optimization_uncertainty": {
                                "competition": "高教社杯全国大学生数学建模竞赛",
                                "problem_type": "resource_optimization_uncertainty",
                                "learning_scope": ["expression", "reasoning_logic"],
                                "layout_use": "forbidden",
                                "summary": {
                                    "body_pages": {"p25": 32},
                                    "figures_per_10_body_pages": {"p25": 5},
                                },
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            profile = {
                "segments": {"abstract_page": 1, "body_pages": 27, "pre_appendix_pages": 27},
                "role_pages": {
                    "problem_framing": [2],
                    "assumptions_and_scope": [3],
                    "model_formulation": [4],
                    "solution_method": [5],
                    "validation": [6],
                    "results_and_mechanism": [7],
                    "limitations": [8],
                },
                "figures": {"count": 4, "per_10_body_pages": 6.0},
                "tables": {"count": 2, "per_10_body_pages": 1.0},
                "question_coverage": {"1": 2, "2": 2, "3": 2, "4": 2},
            }
            audit = audit_profile(
                profile,
                "resource_optimization_uncertainty",
                benchmark_path=benchmark,
                requirements_path=requirements,
            )
        self.assertEqual(audit["benchmark"]["maturity_floor"], 27)
        self.assertEqual(audit["benchmark"]["maturity_floor_source"], "supplied_cap_90_percent")
        self.assertEqual(audit["benchmark"]["competition"], "高教社杯全国大学生数学建模竞赛")
        self.assertEqual(audit["benchmark"]["layout_use"], "forbidden")
        self.assertIn("expression", audit["benchmark"]["learning_scope"])
        self.assertFalse(any("shorter than the applicable maturity floor" in item for item in audit["warnings"]))


if __name__ == "__main__":
    unittest.main()

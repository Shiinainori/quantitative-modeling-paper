#!/usr/bin/env python3
"""Audit whether a problem-analysis note states a testable modeling problem.

This is a rhetorical completeness check, not a judge of whether the modeling
idea is correct. Missing moves remain recommendations, not fabricated facts.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from common import read_text, utc_now, write_json_atomic


MOVES: dict[str, tuple[str, ...]] = {
    "difficulty_and_gap": (
        "难点", "瓶颈", "矛盾", "尚未", "不足", "无法", "难以", "失效", "局限",
        "trade-off", "bottleneck", "gap", "failure", "cannot",
    ),
    "decision_and_scope": (
        "需要回答", "决策", "目标", "输出", "范围", "适用", "研究对象", "约束",
        "decision", "objective", "scope", "constraint", "deliverable",
    ),
    "decomposition": (
        "子问题", "分解", "问题一", "问题二", "问题三", "问题四", "依赖", "递进",
        "subproblem", "decomposition", "dependency",
    ),
    "criterion_and_observation": (
        "判据", "指标", "阈值", "首次穿越", "可观测", "可检验", "终止条件", "误差",
        "criterion", "metric", "threshold", "observable", "tolerance", "falsif",
    ),
    "model_alternative": (
        "替代", "对照", "基线", "相比", "若仅", "反事实", "简化模型", "候选模型",
        "alternative", "baseline", "counterfactual", "instead", "compared",
    ),
    "evidence_and_falsification": (
        "证据", "验证", "残差", "守恒", "敏感性", "鲁棒性", "什么情况下失败", "证伪",
        "evidence", "validate", "residual", "conservation", "sensitivity", "falsif",
    ),
    "boundary_and_uncertainty": (
        "边界", "适用范围", "局限", "不确定性", "假设", "未考虑", "偏差方向",
        "boundary", "limitation", "uncertainty", "assumption", "bias",
    ),
}


def _sentences(text: str) -> list[str]:
    return [item.strip() for item in re.split(r"(?<=[。！？!?])\s+|\n+", text) if item.strip()]


def analyze(text: str) -> dict[str, Any]:
    lowered = text.lower()
    moves: dict[str, dict[str, Any]] = {}
    for name, words in MOVES.items():
        hits = [word for word in words if word.lower() in lowered]
        relevant = [s for s in _sentences(text) if any(word.lower() in s.lower() for word in words)]
        moves[name] = {
            "present": bool(hits),
            "hits": hits,
            "sentence_count": len(relevant),
            "evidence": [sentence[:220] for sentence in relevant[:3]],
        }
    core = ("difficulty_and_gap", "criterion_and_observation", "evidence_and_falsification")
    missing_core = [name for name in core if not moves[name]["present"]]
    present = sum(bool(item["present"]) for item in moves.values())
    score = round(100.0 * present / len(moves), 1)
    recommendations: list[str] = []
    if not moves["difficulty_and_gap"]["present"]:
        recommendations.append("先说明现有答案在哪里失效，再提出模型；不要从方法名开始。")
    if not moves["criterion_and_observation"]["present"]:
        recommendations.append("把问题改写成可观察判据或可检验输出，例如阈值、误差或终止条件。")
    if not moves["model_alternative"]["present"]:
        recommendations.append("至少记录一个被排除的替代模型或判据，并说明比较理由。")
    if not moves["evidence_and_falsification"]["present"]:
        recommendations.append("说明什么证据会支持结论，以及什么结果会使模型失效。")
    if not moves["boundary_and_uncertainty"]["present"]:
        recommendations.append("补充适用边界、主要不确定性和结论偏差方向。")
    return {
        "generated_at": utc_now(),
        "score": score,
        "band": "ready_for_argument_plan" if not missing_core and present >= 6 else "needs_formulation",
        "missing_core": missing_core,
        "moves": moves,
        "recommendations": recommendations,
        "chars": len(text),
        "note": "A lexical diagnostic only; manually confirm that each move is substantive.",
    }


def _markdown(result: dict[str, Any]) -> str:
    lines = [
        "# Problem Formulation Audit",
        "",
        "> 诊断问题提出动作是否完整；关键词命中不能代替实质论证。",
        "",
        f"- Score: **{result['score']} / 100** ({result['band']})",
        f"- Characters: {result['chars']}",
        "",
        "## Moves",
        "",
        "| Move | Present | Sentences | Hits |",
        "|---|---:|---:|---|",
    ]
    for name, item in result["moves"].items():
        lines.append(
            f"| {name} | {'yes' if item['present'] else 'no'} | {item['sentence_count']} | {', '.join(item['hits'][:8])} |"
        )
    if result["recommendations"]:
        lines += ["", "## Revision Priorities", ""]
        lines.extend(f"- {item}" for item in result["recommendations"])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    result = analyze(read_text(args.input))
    result["input"] = str(args.input.resolve())
    if args.report.suffix.lower() == ".json":
        write_json_atomic(args.report, result)
    else:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(_markdown(result), encoding="utf-8", newline="\n")
    print(json.dumps({"score": result["score"], "band": result["band"], "report": str(args.report.resolve())}, ensure_ascii=False))
    return 1 if args.strict and result["band"] != "ready_for_argument_plan" else 0


if __name__ == "__main__":
    raise SystemExit(main())

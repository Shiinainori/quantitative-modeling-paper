#!/usr/bin/env python3
"""Create a resumable workspace without overwriting user artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import utc_now, write_json_atomic
from figure_style import DEFAULT_STYLE


SKILL_NAME = "quantitative-modeling-paper-v0-7-1"


DIRECTORIES = (
    "inputs",
    "analysis",
    "model",
    "code/tests",
    "figures",
    "references/raw",
    "paper/sections",
    "audit",
)

ASSET_FILES = (
    "PROBLEM_FORMULATION.md",
    "BENCHMARK_TASK_MAP.md",
    "PAPER_STRUCTURE_PLAN.md",
    "PAPER_ARGUMENT_PLAN.md",
    "PAPER_LENGTH_EVIDENCE.md",
    "CITATION_CLAIMS.example.jsonl",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--title", required=True)
    parser.add_argument("--language", default="zh")
    parser.add_argument("--kind", default="modeling-competition")
    parser.add_argument("--force-state", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    for relative in DIRECTORIES:
        (root / relative).mkdir(parents=True, exist_ok=True)

    state_path = root / "PROJECT_STATE.json"
    if state_path.exists() and not args.force_state:
        print(f"state exists, preserved: {state_path}")
    else:
        state = {
            "schema_version": 1,
            "title": args.title,
            "language": args.language,
            "kind": args.kind,
            "created_at": utc_now(),
            "source_root": str(root),
            "paths": {},
            "stages": {
                "analysis": "pending",
                "modeling": "pending",
                "implementation": "pending",
                "figures": "pending",
                "writing": "pending",
                "compilation": "pending",
                "similarity": "pending",
            },
            "tools": {},
            "receipts": {},
        }
        write_json_atomic(state_path, state)
        print(f"created: {state_path}")

    sources_path = root / "inputs" / "SOURCES.json"
    if not sources_path.exists():
        write_json_atomic(
            sources_path,
            {
                "schema_version": 1,
                "sources": [],
                "notes": "Add every official source, dataset, and template here.",
            },
        )
        print(f"created: {sources_path}")
    else:
        print(f"source inventory preserved: {sources_path}")

    seed_files = {
        "analysis/PROBLEM_FACTS.json": {
            "schema_version": 1,
            "source_files": [],
            "facts": [],
            "notes": "Fill from the original problem. Do not use assumed values here.",
        },
        "analysis/CAPABILITY_CHECKLIST.json": {
            "schema_version": 1,
            "capabilities": [],
        },
        "analysis/PROBLEM_TYPE.json": {
            "schema_version": 1,
            "primary_type": None,
            "secondary_types": [],
            "catalog_version": "0.5.0",
            "classification_evidence": [],
            "notes": "Classify from the supplied problem contract; do not copy a previous problem type by letter.",
        },
        "model/MODEL_CONTRACT.json": {
            "schema_version": 1,
            "questions": [],
        },
        "RESULTS.json": {
            "schema_version": 1,
            "run": {"status": "pending"},
            "questions": {},
        },
        "figures/FIGURES.json": {
            "schema_version": 2,
            "figures": [],
        },
        "figures/STYLE.json": DEFAULT_STYLE,
        "analysis/COMPETITION_REQUIREMENTS.json": {
            "schema_version": 2,
            "policy": "User-supplied competition rules and templates override generic skill defaults.",
            "rule_provenance": {
                "classes": {
                    "official_current": 1,
                    "official_series": 2,
                    "regional": 3,
                    "template": 4,
                    "user_supplied_unclassified": 5,
                    "corpus_observation": 6,
                    "fallback": 7
                },
                "interpretation": "Lower authority rank overrides higher values. Corpus observations and fallbacks are not official rules."
            },
            "sources": [],
            "requirements": [],
            "unresolved": [],
            "warnings": [],
        },
        "analysis/FORMAT_AUTHORITY.json": {
            "schema_version": 1,
            "status": "blocked",
            "confirmed_by": None,
            "user_response": "",
            "template": None,
            "committee_rules": [],
            "confirmed_fields": [],
            "unresolved_fields": [
                "page_geometry",
                "fonts",
                "margins",
                "heading_hierarchy",
                "table_of_contents",
                "page_breaks",
                "page_limit",
                "anonymity",
                "submission_format",
                "emphasis_policy",
                "figure_and_table_layout",
            ],
            "policy": (
                "Layout and format rules must come from the user's current template or "
                "organizer rules. The assistant must not confirm format authority on the "
                "user's behalf, and benchmark papers are never a layout authority."
            ),
            "allowed_while_blocked": [
                "problem_analysis",
                "modeling",
                "implementation",
                "evidence_figures",
                "literature_verification",
                "benchmark_learning",
            ],
            "blocked_while_blocked": [
                "paper_writing",
                "final_figure_and_table_layout",
                "pdf_compilation",
                "submission_layout_review",
            ],
            "notes": "Writing and compilation remain blocked until the user answers the format questions or supplies the current template and organizer rules.",
        },
    }
    for relative, value in seed_files.items():
        path = root / relative
        if not path.exists():
            write_json_atomic(path, value)
            print(f"created: {path}")

    readme = root / "README.md"
    if not readme.exists():
        readme.write_text(
            "# Modeling Project\n\n"
            f"This workspace is managed by `{SKILL_NAME}`.\n\n"
            "Parse supplied rules with an explicit provenance class, classify the\n"
            "problem type, then generate and refine `PAPER_STRUCTURE_PLAN.md`.\n"
            "Writing remains blocked until the user confirms\n"
            "`analysis/FORMAT_AUTHORITY.json` by answering format questions or\n"
            "supplying the current template and organizer rules.\n"
            "When a benchmark corpus is used, complete\n"
            "`BENCHMARK_TASK_MAP.md`, then complete `PAPER_ARGUMENT_PLAN.md` before\n"
            "writing. Record each cited claim in `references/CITATION_CLAIMS.jsonl`\n"
            "and every figure's argument role in `figures/FIGURES.json`.\n"
            "Run workflow, literature, similarity, formulation, and paper-quality audits\n"
            "before treating any output as final.\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"created: {readme}")

    assets_dir = Path(__file__).resolve().parents[1] / "assets"
    for name in ASSET_FILES:
        target = root / name
        source = assets_dir / name
        if not target.exists() and source.is_file():
            target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
            print(f"created: {target}")

    claims_path = root / "references" / "CITATION_CLAIMS.jsonl"
    if not claims_path.exists():
        claims_path.write_text("", encoding="utf-8", newline="\n")
        print(f"created: {claims_path}")

    code_readme = root / "code" / "README.md"
    if not code_readme.exists():
        code_readme.write_text(
            "# Code\n\nRecord the interpreter, dependencies, run command, entry point,\n"
            "inputs, outputs, seed, and expected runtime here before execution.\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"created: {code_readme}")

    print(json.dumps({"root": str(root), "status": "initialized"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Quantitative Modeling Paper

`quantitative-modeling-paper-v0-5` is a portable skill for producing, reviewing,
and packaging quantitative modeling papers. It covers problem interpretation,
model formulation, implementation checks, figure evidence, literature
verification, manuscript drafting, PDF compliance, and final quality review.

## What It Is For

Use this skill when the task requires a defensible quantitative report or a
competition-style paper, including:

- mathematical, statistical, optimization, simulation, or data-analysis tasks;
- multi-question competitions with changing page and formatting rules;
- evidence-backed literature reviews with traceable citation records;
- figures and tables that must express an argument rather than decorate text;
- conversion of an existing draft into a coherent academic manuscript;
- local self-audits for structure, writing quality, literature integrity, and
  PDF readiness.

The workflow is generic. Rules supplied with the current task take precedence;
observations from exemplar papers are treated as calibrated evidence, never as a
universal template.

## Installation

Place the directory in the skills directory used by the target agent runtime.
The directory name must remain `quantitative-modeling-paper-v0-5` so that it
matches the `name` field in `SKILL.md`.

Python 3.10 or later is recommended. The core auditing tools use the Python
standard library. Figure-style validation and chart generation require
`matplotlib`; PDF profiling and visual page packs require `pypdfium2`. Both are
included in `requirements-dev.txt`. PDF compilation additionally requires a
local LaTeX distribution with Chinese-language support when the manuscript is
written in Chinese.

## Quick Start

Initialize a project workspace:

```powershell
python scripts/init_project.py --root ./paper-project --title "Project Title"
```

Check the skill bundle and its command-line interfaces:

```powershell
python scripts/self_check.py --root .
python scripts/skill_manifest.py --root . --check
```

Run the test suite:

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -p "test_*.py"
```

## Core Workflow

1. Inventory official inputs, constraints, templates, and supplied results.
2. Classify the problem and record an explicit question-to-model map.
3. Select a structure that fits the current task and its source rules.
4. Build the model, executable checks, and evidence ledger.
5. Verify each reference through a provider response before citing it.
6. Draft each section as an argument with decisions, comparisons, mechanisms,
   and boundaries rather than as a run log.
7. Audit structure, prose, visual evidence, literature, and compilation.
8. Deliver a text-readable PDF or the document format required by the task.

Read `SKILL.md` for the complete operating procedure and progressive references.

## HTTP Identity

Crawling and scholarly clients use a neutral default identity. Set
`QUANTITATIVE_MODELING_PAPER_USER_AGENT` to supply a different identifiable
identity required by a user or provider. The same value is used for robots
checks and actual requests. Respect site terms, rate limits, copyright, and
access controls.

## Literature Integrity

Never invent a reference from memory. Search or resolve it with
`scripts/literature_gate.py`, retain the raw provider response, and record the
claim locator used in the manuscript. The final audit must either pass or remain
explicitly unresolved; it must not be replaced with a plausible-looking citation.

## Portability

Generated reports use relative paths and must not expose host directory names,
user names, credentials, or private workspace locations. The manifest contains
relative SHA-256 paths only.

## Verification

Before publication, run:

```powershell
python -m unittest discover -s tests -p "test_*.py"
python scripts/self_check.py --root .
python scripts/skill_manifest.py --root . --check
```

## Author

椎名祈り

## License

MIT License. See `LICENSE`.

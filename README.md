# Quantitative Modeling Paper

`quantitative-modeling-paper-v0-7-4-beta` is a portable skill for evidence-backed
modeling, academic writing, literature verification, figure review, and
text-readable PDF delivery. The repository URL retains its original `v0.5`
name for continuity; the source tree in this iteration is skill version
`0.7.4-beta`.

## Iteration Status

- Version: `0.7.4-beta`
- Author: 椎名祈り
- Channel: beta source iteration
- Release policy: the verified `v0.7.1` release remains the stable downloadable
  release. This beta is source-only until its workflow and tests are accepted.

## Capabilities

- Converts competition inputs and current organizer rules into a traceable
  modeling workspace.
- Requires a user-facing execution preflight that states which supplementary
  inputs are missing and blocks execution until mandatory items are answered.
- Enforces a compact judge-facing paper shape: one-page restatement, short
  assumption bullets, one model section per question, answer-first results, no
  body bold, and a fixed validation-then-generalization ending.
- Maintains an agent-facing `work/MATH_WORKLOG.md` so derivations, code anchors,
  intermediates, and corrections survive long-context injection or compaction.
- Keeps the established modeling stages and embeds claim-trace, math-proof,
  cross-check, rubric, repair, format, verify, and delivery receipts into them.
- Requires user-confirmed format authority before manuscript writing or PDF
  compilation.
- Separates benchmark writing logic from benchmark page furniture and keeps
  learned observations isolated by competition; the local static paper library
  remains one secondary reference rather than an authority.
- Audits argument roles, body continuity, assumptions, model generalization,
  figure variety, palette color contrast, tables, and PDF readability.
- Requires each diagram figure to declare a layout family and rationale that fit
  its argument role, rejects a single reused pipeline, and reads reference
  diagrams from a configurable template folder instead of a hard-coded path.
- Measures rendered figure geometry (clipping, text overlap, cross-panel label
  intrusion, legend-over-data, annotation-over-curve, axis-label crowding) and
  treats errors as blocking.
- Renders the compiled PDF page by page and blocks half-empty pages, bottom
  voids, and internal float voids left by `[htbp]` placement, using body-relative
  ink density and internal white-band measurement.
- Verifies cited works through provider records and retained raw evidence;
  citations cannot be invented from model memory.
- Supports local-only similarity screening with an explicit user threshold and
  does not require an external plagiarism service.

## Requirements

Python 3.10 or later is recommended. Core tools use the Python standard
library. Figure validation requires `matplotlib`; PDF page profiling requires
`pypdfium2`. Both are listed in `requirements-dev.txt`. Chinese PDF compilation
also requires a local XeLaTeX and BibTeX environment.

## Quick Start

Initialize a workspace:

```powershell
python scripts/init_project.py --root ./paper-project --title "Project Title"
```

New workspaces default to `gate_profile: integrated`. Use
`--gate-profile legacy` only when intentionally preserving the 0.7.1 stage
checks for an old workspace.

Run the validation suite:

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -p "test_*.py"
python scripts/self_check.py --root .
python scripts/skill_manifest.py --root . --check
python scripts/page_layout_check.py --root ./paper-project --strict
```

## Main Workflow

1. Ask for and record missing preflight inputs; do not start substantive work
   until mandatory items are answered.
2. Inventory task files, current rules, templates, and supplied results.
3. Classify the problem and map each question to its model and evidence.
4. Confirm format authority before drafting or compiling.
5. Build executable models, diagnostics, result ledgers, and figures.
6. Verify literature existence and claim scope before citation.
7. Write continuous academic prose, then run the integrated Z3/Z4 review gates.
8. Compile, run format/verify, screen similarity locally, and complete delivery.

The detailed contracts are in `references/gate-integration.md`. Old stage names
remain available in `workflow_check.py`; `gate_check.py` validates the combined
preflight, claim trace, verdicts, and repair ledger.

Read `SKILL.md` for the complete procedure and `references/` for stage-specific
rules. `VERSION_HISTORY.md` records capability changes.

## Network And Literature

Scholarly verification uses OpenAlex, Crossref, DataCite, and arXiv public APIs
with a neutral configurable HTTP identity. Raw provider responses and hashes
remain local to the working project. Users must respect provider terms, rate
limits, robots policies, copyright, and access controls.

Set `QUANTITATIVE_MODELING_PAPER_USER_AGENT` only when a user or provider
requires a different identifiable identity. The same value is used for robots
checks and actual requests.

## Portability And Privacy

Generated audit reports use relative paths. Do not commit credentials, private
keys, personal data, private workspace locations, downloaded papers, or raw
provider responses unless redistribution is explicitly permitted.

## License

MIT + No Capture License (MITNC-1.1). See `LICENSE`.

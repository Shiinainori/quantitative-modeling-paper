# Quantitative Modeling Paper

`quantitative-modeling-paper-v0-7-1` is a portable skill for evidence-backed
modeling, academic writing, literature verification, figure review, and
text-readable PDF delivery. The repository URL retains its original `v0.5`
name for continuity; the source tree in this iteration is skill version
`0.7.1`.

## Iteration Status

- Version: `0.7.1`
- Author: 椎名祈り
- Channel: source iteration
- Release policy: this iteration adds no tag, GitHub Release, installer, ZIP,
  or other downloadable release asset.

## Capabilities

- Converts competition inputs and current organizer rules into a traceable
  modeling workspace.
- Requires user-confirmed format authority before manuscript writing or PDF
  compilation.
- Separates benchmark writing logic from benchmark page furniture and keeps
  learned observations isolated by competition.
- Audits argument roles, body continuity, evidence emphasis, assumptions,
  model generalization, figures, tables, and PDF readability.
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

Run the validation suite:

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -p "test_*.py"
python scripts/self_check.py --root .
python scripts/skill_manifest.py --root . --check
```

## Main Workflow

1. Inventory task files, current rules, templates, and supplied results.
2. Classify the problem and map each question to its model and evidence.
3. Confirm format authority before drafting or compiling.
4. Build executable models, diagnostics, result ledgers, and figures.
5. Verify literature existence and claim scope before citation.
6. Write continuous academic prose rather than a process log.
7. Audit structure, rhetoric, figures, literature, similarity policy, and PDF
   compliance.
8. Deliver the format required by the current competition or user.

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

MIT License. See `LICENSE`.

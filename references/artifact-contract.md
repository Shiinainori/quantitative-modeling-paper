# Artifact Contract

## Purpose

The artifact contract prevents a polished document from hiding missing reasoning,
data, code, figures, or provenance. It is intentionally stricter than a filename
check but does not judge prose quality.

## Project State

`PROJECT_STATE.json` records:

- title, language, competition or report type;
- `gate_profile`: `integrated` for the fused Z3-Z5 workflow or `legacy` for the original stage checks;
- source root and source-file inventory;
- stage status: `pending`, `in_progress`, `passed`, `blocked`;
- template and tool choices;
- path overrides for non-standard workspaces;
- the last workflow, literature-audit, and local-similarity-audit receipts.

Never mark a stage passed from memory. Update it only after its required evidence
exists.

## Source Inventory

`inputs/SOURCES.json` contains an array of source records:

```json
{
  "schema_version": 1,
  "sources": [
    {
      "path": "inputs/problem.pdf",
      "kind": "problem",
      "sha256": "<computed>",
      "notes": "official problem statement"
    }
  ]
}
```

For transformed or OCR sources, record both the original and extracted file.
Raw values and units must come from the source, not from a later summary.

## Execution Preflight

`analysis/EXECUTION_PREFLIGHT.json` records the user-facing intake conversation
before substantive execution. It starts with `status: needs_user_input` and
must not become `ready` through an assistant-only flag.

Required items describe the task source, deliverable/scope/language, current
rules or template (or explicit absence plus the needed layout answers), the
expected body page count (or an explicit no-cap statement) with hard-cap status
and review tolerance, and any run-specific scope. A page target must contain a
parsable page count or be `not_applicable` with a reason. Provided items cite
user evidence; omitted items are `not_applicable` only with a reason.
`assistant_prompted_user` and `user_answered` must both be true, and
`missing_required` must be empty.

Conditional items record whether the local static paper library is used as one
reference, the literature scope, and the user-specified similarity threshold and
local corpus when screening is requested. A library reference never becomes a
layout or factual authority.

## Format Authority

`analysis/FORMAT_AUTHORITY.json` is the hard gate between evidence work and
paper production. It starts as `blocked` and may become `confirmed` only when
the user supplies real format evidence. The assistant must not confirm it on the
user's behalf.

```json
{
  "schema_version": 1,
  "status": "confirmed",
  "confirmed_by": "user",
  "user_response": "User's answer to the concrete layout and format questions.",
  "template": {"path": "inputs/current-template.tex"},
  "committee_rules": [{"path": "inputs/current-rules.pdf"}],
  "confirmed_fields": ["page_geometry", "fonts", "table_of_contents"],
  "unresolved_fields": ["page_limit"],
  "notes": "Unresolved fields remain warnings, not invented rules."
}
```

Rules:

- `confirmed_by` must be exactly `user`.
- At least one evidence source must be non-empty: `user_response`, a current
  template file, or an organizer-rule file.
- A bare `status: confirmed` flag is invalid.
- While blocked, analysis, modeling, implementation, evidence computation,
  literature verification, and competition-isolated corpus learning may proceed.
- While blocked, manuscript drafting, final figure/table layout, PDF compilation,
  and submission-layout claims are forbidden.
- Benchmark papers are never a format authority. They may inform expression,
  reasoning logic, problem formulation, and argument structure only.

## Stage Artifacts

### Analysis

- `analysis/PROBLEM_ANALYSIS.md`
- `analysis/PROBLEM_FACTS.json`
- `analysis/CAPABILITY_CHECKLIST.json`
- optional figure plan in `analysis/FIGURE_PLAN.json`

### Modeling

- `model/MODELING_REPORT.md`
- `model/MODEL_CONTRACT.json`

### Implementation

- `code/` with a documented entry point
- `code/README.md`
- `RESULTS.json`
- `RESULTS.md`
- `audit/CAPABILITY_AUDIT.json`

### Figures

- `figures/` with generated vector or raster files
- `figures/FIGURES.json`
- `figures/FIGURE_REPORT.md`
- figure-generating source next to the figure or linked from the manifest

### Paper

- `paper/main.tex`
- `paper/sections/*.tex`
- `paper/references.bib` when references are used
- `references/literature.jsonl`
- `references/LITERATURE_AUDIT.json`
- `references/SIMILARITY_AUDIT.json` after the final PDF exists
- `paper/main.pdf`
- `paper/COMPILE_REPORT.md`

### Integrated Gate Reviews

- `paper/CLAIM_TRACE.json`
- `audit/verdicts/mathproof.json`
- `audit/verdicts/cross.json`
- `audit/verdicts/rubric.json`
- `audit/verdicts/repair.json`
- `audit/verdicts/format.json`
- `audit/verdicts/verify.json`
- `audit/verdicts/delivery.json`
- `audit/REPAIR_LEDGER.jsonl`
- `audit/GATE_CHECK.json` after aggregate validation

Each verdict carries relative input paths with SHA-256 hashes, a full or
incremental round, check evidence, issues, and a status. Any changed input
invalidates its old verdict. The review gates are read-only; only the scoped
repair stage edits manuscript artifacts and appends resolution evidence.

## Minimal JSON Contracts

### Problem facts

```json
{
  "schema_version": 1,
  "source_files": [],
  "facts": [
    {
      "id": "F1",
      "name": "parameter or condition",
      "value": null,
      "unit": "",
      "source": "file/page/table",
      "raw_quote": "",
      "used_by": ["Q1"]
    }
  ]
}
```

If the problem has no numeric facts, use an empty `facts` array and explain why
in `notes`. Never fill a missing value with an assumed constant without marking
it as an assumption in the model.

### Capability checklist

```json
{
  "schema_version": 1,
  "capabilities": [
    {
      "id": "Q1-C1",
      "question": "Q1",
      "name": "required capability",
      "required": true,
      "evidence_type": "numeric|artifact|semantic",
      "falsifiable_check": "observable condition that would fail",
      "required_evidence": ["RESULTS.json#/q1/..."]
    }
  ]
}
```

### Model contract

```json
{
  "schema_version": 1,
  "questions": [
    {
      "id": "Q1",
      "objective": "",
      "decision_variables": [],
      "parameters": [],
      "constraints": [],
      "equations": [],
      "algorithm": [],
      "validation": [],
      "limitations": []
    }
  ]
}
```

### Results

```json
{
  "schema_version": 1,
  "run": {
    "command": "",
    "python": "",
    "started_at": "",
    "completed_at": "",
    "status": "success"
  },
  "questions": {
    "Q1": {
      "status": "success",
      "metrics": {},
      "outputs": [],
      "warnings": []
    }
  }
}
```

### Figure manifest

```json
{
  "schema_version": 1,
  "figures": [
    {
      "id": "fig_q1_comparison",
      "file": "figures/fig_q1_comparison.pdf",
      "source": "figures/make_q1_comparison.py",
      "data": ["RESULTS.json#/questions/Q1"],
      "purpose": "compare candidate methods",
      "caption_claims": []
    }
  ]
}
```

### Similarity audit

```json
{
  "schema_version": 1,
  "kind": "local_text_similarity_screening",
  "local_only": true,
  "network_access": false,
  "external_service_called": false,
  "threshold_percent": null,
  "threshold_source": "user_specified",
  "threshold_explicit": true,
  "candidate": "paper/main.pdf",
  "reference_corpus": "references/local-corpus",
  "metrics": {
    "external_similarity_percent": 0,
    "max_source_similarity_percent": 0,
    "internal_duplication_percent": 0
  },
  "candidate_inventory": [],
  "reference_inventory": [],
  "limitations": [],
  "passed": true
}
```

The null threshold is unresolved, not a default. Every real report must store the
numeric value explicitly supplied by the user, and the workflow gate rejects a
missing or null threshold. No field may authorize an external service call;
`local_only` must remain true.

## Path Overrides

When an existing project uses other paths, add a `paths` object to
`PROJECT_STATE.json` and keep it stable. Do not duplicate authoritative outputs
in two locations.

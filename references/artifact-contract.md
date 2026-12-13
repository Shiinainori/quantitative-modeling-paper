# Artifact Contract

## Purpose

The artifact contract prevents a polished document from hiding missing reasoning,
data, code, figures, or provenance. It is intentionally stricter than a filename
check but does not judge prose quality.

## Project State

`PROJECT_STATE.json` records:

- title, language, competition or report type;
- source root and source-file inventory;
- stage status: `pending`, `in_progress`, `passed`, `blocked`;
- template and tool choices;
- path overrides for non-standard workspaces;
- the last workflow and literature-audit receipts.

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
- `paper/main.pdf`
- `paper/COMPILE_REPORT.md`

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

## Path Overrides

When an existing project uses other paths, add a `paths` object to
`PROJECT_STATE.json` and keep it stable. Do not duplicate authoritative outputs
in two locations.

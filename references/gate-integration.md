# Integrated Paper Gates

The workflow keeps the established stages: intake, analysis, modeling,
implementation, figures, writing, compilation, and similarity screening. The
Z3-Z5 review structure is embedded into those stages instead of creating a
disconnected second pipeline.

| Established stage | Integrated review | Purpose |
|---|---|---|
| Intake | execution preflight and format authority | confirm missing user inputs before substantive execution |
| Writing | claim trace, math-proof, cross-paper consistency, writing rubric, repair | keep the paper an evidence-backed argument rather than a process log |
| Compilation | format review and final verification | separate template/layout decisions from mathematical content |
| Similarity screening | local similarity report and delivery review | confirm final PDF identity, readability, package scope, and user-controlled threshold |

`PROJECT_STATE.json` records `gate_profile`:

- `integrated` is the default for new workspaces and enables the added review gates.
- `legacy` preserves the 0.7.1 stage checks for old or explicitly migrated workspaces.

The fine-grained gate commands remain callable for repair and audit:
`mathproof`, `cross`, `rubric`, `repair`, `format`, `verify`, and `delivery`.

## Execution Preflight

Before executing substantive work, inspect the request and supplied files. Tell
the user which additional information is required for this particular run.
Do not ask for items already present and do not invent missing answers.

The preflight is recorded in `analysis/EXECUTION_PREFLIGHT.json`. Its mandatory
items normally cover:

- the problem statement, datasets, supplied results, and workspace/files;
- the exact deliverable, question scope, language, and revision boundary;
- the current competition/organizer rules or template, or an explicit statement
  that none exists plus the layout answers required before writing or PDF work;
- when requested, the scope of the local static paper library and the scope of
  literature use;
- when final similarity screening is requested, the user-specified threshold
  and a local reference corpus.

Each required item ends as `provided` with user evidence or as `not_applicable`
with a reason. The assistant records that it presented the checklist and that
the user answered. Until `status` is `ready` or `ready_with_limitations`, the
workflow is blocked. A bare status flag is invalid.

## Local Static Paper Library

The local static paper library remains a supported reference, alongside the
problem source, current rules/template, computed results, and verified
literature. It may inform problem formulation, reasoning moves, argument
structure, model-selection logic, and prose calibration. It is never the layout
authority and does not override a supplied template or official rule.

Record its use through the existing benchmark task map and corpus notes. Keep
competitions isolated and abstract learned moves rather than copying prose,
page furniture, page limits, colors, or visual arrangement.

## Claim Trace

`paper/CLAIM_TRACE.json` links material manuscript claims to evidence:

```json
{
  "schema_version": 1,
  "claims": [
    {
      "id": "Q1-C03",
      "claim_type": "numeric_result",
      "paper_anchor": {"path": "paper/main.tex", "anchor": "sec:q1-results"},
      "evidence": [
        {"path": "RESULTS.json", "anchor": "/questions/Q1/objective_value"}
      ]
    }
  ]
}
```

Allowed claim types are `definition`, `assumption`, `method`, `formula`,
`numeric_result`, `qualitative_conclusion`, and `limitation`. Every evidence
anchor must resolve inside an existing in-workspace file: JSON files use a
resolvable JSON Pointer, while text and source files use a line marker, label,
heading, or unambiguous literal anchor. Numeric claims must map to `RESULTS.json`
or `RESULTS.md`; method/formula claims must map to the model contract or
implementation.

## Verdict Contract

Read-only review gates write `audit/verdicts/<gate>.json`:

```json
{
  "schema_version": 1,
  "gate": "mathproof",
  "domain": "Z3",
  "round": 1,
  "mode": "full",
  "status": "pass",
  "scope": ["formula:eq:objective", "claim:Q1-C03"],
  "inputs": [
    {"path": "paper/main.tex", "sha256": "<sha256>"}
  ],
  "checks": [
    {"id": "MP-01", "status": "pass", "evidence": ["model/MODEL_CONTRACT.json#/Q1/equations"]}
  ],
  "issues": [],
  "advisories": []
}
```

Required input sets:

- `mathproof`: math worklog, claim trace, model contract, `RESULTS.json`,
  manuscript source;
- `cross`: claim trace, figure manifest, manuscript source;
- `rubric`: manuscript source plus the relevant quality/structure audits;
- `repair`: math-proof, cross, rubric verdicts and the repair ledger;
- `format`: format authority, competition requirements, manuscript source;
- `verify`: manuscript source, final PDF, compile report;
- `delivery`: final PDF, local similarity audit, verify verdict.

Every input path is relative to the workspace and carries the current SHA-256.
A changed artifact invalidates an old verdict. A gate must not edit its inputs.
The validator computes hashes and flags stale or out-of-workspace inputs.

Statuses are:

- `pass`: all blocking issues in scope are closed and no recorded check fails;
- `fail`: at least one blocking issue or failed check remains;
- `blocked`: required input, dependency, or verification capability is unavailable;
- `not_applicable`: the scope genuinely does not apply and an authority/reason is recorded; it does not count as a pass.

The scripts validate structure, evidence anchors, hashes, status consistency,
and closure. They do not prove mathematical truth or replace the substantive
review required to write a defensible verdict.

## First Full Round and Incremental Recheck

Use `mode: "full"` on the first review of a gate. After targeted repair, an
incremental verdict uses `mode: "incremental"` and records a smaller
`previous_round` and explicit `scope`. Recheck previous issues plus the changed
dependency closure. If results, the model contract, the claim trace, or the
paper structure changes materially, the affected gates return to a full review.

Read-only gates cannot rewrite the manuscript. Repair is scoped to a recorded
issue. A model or result defect returns to modeling or implementation rather
than being hidden by changing paper wording.

## Repair Ledger

`audit/REPAIR_LEDGER.jsonl` is append-only. Each line records one resolution:

```json
{"entry_id":"R-001","issue_id":"MP-001","gate":"mathproof","disposition":"fixed","evidence":["paper/main.tex#eq:objective","src/q1.py#constraints"],"recheck":"mathproof round 2 MP-01"}
```

Allowed dispositions are `open`, `reopened`, `fixed`, `not_reproduced`,
`deferred`, and `out_of_scope`. Blocking issues cannot produce a pass until they
are closed with evidence; a deferred blocking issue needs explicit user
acceptance and must remain visible in the final report. For a resolved issue,
the verdict's `resolution.entry_id` must match the same ledger row's `entry_id`,
gate, issue, and disposition.

## Format and Delivery Separation

`format` changes only template/layout mechanics backed by the current user or
organizer rules. It cannot change model facts, values, formulas, citations, or
conclusions. `verify` checks the final source/PDF relationship, text layer,
readability, compile integrity, and absence of internal audit files in the
paper. `delivery` checks the submitted package after local similarity screening.

Any similarity-driven prose change returns to repair and re-runs affected
format, verify, and similarity checks. Literal text similarity and citation
validity are separate questions.

## Commands

```text
python <skill-root>/scripts/workflow_check.py --root <workspace> --stage writing
python <skill-root>/scripts/workflow_check.py --root <workspace> --stage compile
python <skill-root>/scripts/workflow_check.py --root <workspace> --stage similarity
python <skill-root>/scripts/workflow_check.py --root <workspace> --stage mathproof
python <skill-root>/scripts/gate_check.py --root <workspace> --gate all
```

`workflow_check.py` keeps all established stage names. In an integrated
workspace, the writing, compilation, and similarity stages also enforce their
embedded Z3-Z5 gates.

# Final Review Gates

## Evidence Before Repair

Classify every finding:

- **verified failure**: a required file is missing, a number contradicts its
  source, a constraint is violated, a citation is unresolved, a PDF is stale, or
  a rendered artifact has a concrete defect.
- **needs evidence**: a number lacks a trace, a source was not inspected, or a
  semantic claim is unconfirmed.
- **advisory**: style, density, sentence shape, figure count, or prose preference.
- **check unavailable**: missing dependency, provider outage, timeout, or tool
  error.

Only verified failures justify content repair. Unavailable checks remain
unavailable and prevent an "all passed" claim.

## Freshness

A passing report is valid only for the artifact hash it checked. Re-run affected
checks after changes to:

- source data;
- facts or model contract;
- code or results;
- figures;
- bibliography or literature ledger;
- manuscript source;
- final PDF.
- local reference corpus or similarity threshold.

## Completion Matrix

| Area | Required evidence |
|---|---|
| Execution preflight | ready `analysis/EXECUTION_PREFLIGHT.json` with user evidence, missing-item closure, and any limitations |
| Format authority | user-confirmed `analysis/FORMAT_AUTHORITY.json` with a non-empty user answer or current template/organizer-rule file; `confirmed_by: user` |
| Competition rules | source-classed requirements report, resolved scope, unresolved items |
| Problem-type structure | catalog classification, role-based structure plan, authoritative PDF segment audit |
| Problem formulation | question ladder, criterion, alternative, falsification, boundary |
| Benchmark learning | source registry, request policy/log, abstracted notes, no full text/images in chat |
| Visual-assisted reading | native text/OCR first, bounded local visual pack, vision cross-checks, no full pages retained in context |
| Problem scope | source map, analysis, facts |
| Model | model report and model contract |
| Code | run command, result artifacts, capability audit |
| Figures | files, sources, argument roles, chart types, data mappings, print checks, render review |
| Literature | verified ledger, raw hashes, strict audit; or explicit `not_applicable` status when the manuscript has zero citation keys |
| Similarity | local-only report bound to final PDF, explicit user threshold, both external metrics checked, all corpus files screenable, limitations stated |
| Paper | complete source, no placeholders |
| Claim trace | non-empty `paper/CLAIM_TRACE.json`; every material claim has a paper anchor and resolvable model/result/figure/literature evidence |
| Math worklog | `work/MATH_WORKLOG.md` carries a verified entry per derivation, code anchors resolve, and suspect or refuted entries have a revision |
| Z3-Z4 writing gates | fresh passing math-proof, cross, rubric, and repair verdicts bound to current input hashes, with resolved blocking issues in the repair ledger |
| Z5 format and verify | fresh passing format and verify verdicts; layout changes do not alter content, and the final PDF/source relation is checked |
| Local static library | optional preflight-declared scope, competition-isolated notes, hashes, and abstracted writing/reasoning moves; never a layout or factual authority |
| Writing quality | quality audit score, no critical issues, human read-through |
| Output | fresh PDF/document, compile report, local similarity audit, and passing delivery verdict |

## Final Response

Report:

- what was produced and where;
- which checks passed;
- which checks were unavailable;
- any unresolved limitation or required human action;
- the exact strict literature-gate status.
- the exact local-only similarity status, user threshold, external and
  single-source metrics, and the fact that no external service was called.

Never convert a skipped or unavailable check into a pass. Never claim that a
reference exists unless the gate found a provider record.

## Writing-Specific Review

Set a paper to "complete" only after checking:

- `analysis/FORMAT_AUTHORITY.json` is confirmed by the user, not by the
  assistant, and has real evidence rather than a bare status flag; if it is
  blocked, no manuscript or submission PDF may be reported as complete;
- each question has a model increment or decisive criterion, not only results;
- the paper’s section order follows the supplied competition/template or states a reasoned deviation;
- the problem type was classified from the task contract rather than the problem letter;
- the body-page limit comes from the current supplied rule, while same-type corpus
  page ranges form an advisory maturity band;
- the body segment and reference/appendix boundaries were measured from the final PDF;
- a body far below the same-type benchmark range was reviewed for missing
  derivation, comparison, validation, or mechanism rather than accepted as
  automatically concise;
- the formulation explains why the obvious calculation is insufficient before naming a method;
- important numbers are followed by comparison, mechanism, and consequence;
- model reduction and method choices have explicit reasons;
- a sensitivity or counterfactual supports the main conclusion;
- limitations state bias direction and applicable conditions;
- abstract paragraphs carry actual findings, not generic method labels;
- abstract text remains visually readable; a long abstract was not compressed to
  an unreadably small font merely to satisfy a one-page convention;
- when emphasis is permitted, the paper uses a restrained hierarchy: decisive
  abstract results or a key formula plus short body anchors for the decisive
  assumption consequence, model term or constraint, result/comparison,
  validation/failure condition, and generalization boundary that actually occur;
  when prohibited, the prohibition is recorded and obeyed rather than treated as
  an unexplained omission;
- emphasis does not mark whole sentences, paragraphs, headings, generic method
  labels, workflow terms, or every metric;
- multi-question work has an overall technical-route visual where appropriate;
- no workflow jargon or artifact-report prose remains;
- passages explain a problem, criterion, model decision, evidence, consequence,
  and boundary rather than the author's chronology of tool use;
- the appendix is a reproducibility record, not an audit trail: it states the
  environment and dependencies, is organized by question or function, and
  contains no internal checker, build, similarity, workflow, or prompt files;
- no appendix sentence instructs a future author (`if later ...`, `do not cite
  from memory`, or similar); such text is replaced by data, method, output, or
  limitation content;
- paragraph openings are not dominated by repeated "不是/并非……而是……" templates;
- model generalization distinguishes reusable structure from object-specific
  constraints and parameters that must be rebuilt;
- `paper_quality_audit.py` reports no critical issue and the strict score meets
  the configured threshold.
- `paper_structure.py audit` reports no critical role gap or supplied-rule
  violation after final compilation.
- `figure_style.py audit --strict` passes the semantic schema-2 manifest, not
  only the color/format checks.
- citation metrics are computed from LaTeX citation commands or body citations
  only, not from bibliography entry numbers.
- similarity screening was run locally with a user-supplied threshold; a passing
  report is not described as an official plagiarism result.

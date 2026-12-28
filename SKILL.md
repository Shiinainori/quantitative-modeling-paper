---
name: quantitative-modeling-paper-v0-7-4-beta
description: Build, write, and audit an end-to-end quantitative modeling paper with an execution preflight, a compact judge-facing paper shape (one-page restatement, short assumption bullets, one-question-one-model sections, answer-first figures, no body bold, fixed validation-then-generalization ending), an agent-facing math worklog that survives context compaction, source-ranked competition rules, preserved stage workflow, integrated claim-trace and Z3-Z5 review gates, portable self-checks, neutral configurable HTTP identity, generic problem-type catalog, corpus-derived structure benchmarks, semantic figure checks with color-contrast enforcement, dynamic problem formulation, existence-and-claim verified literature, local static paper-library learning, local-only similarity screening with an explicit user threshold, and PDF compliance checks. Use whenever the user asks for 数学建模、统计建模、数据分析竞赛、课程设计、科研复现、竞赛论文、建模报告、结果图表、论文质量改进、优秀论文学习、官方论文爬取分析、LaTeX 论文 or wants to continue, repair, or rewrite an existing modeling-paper workspace, even if they do not name this skill explicitly.
metadata:
  version: "0.7.4-beta"
  channel: "beta-source-iteration"
  author: "椎名祈り"
  source: "GitHub"
  signature: "椎名祈り · 版本迭代"
  writing_focus: "compact judge-facing paper shape, agent-facing math worklog for long-context recovery, execution preflight with explicit user inputs, preserved workflow with integrated Z3-Z5 review gates, evidence-linked claims, read-only review, scoped repair, user-confirmed format authority, verified literature, and bounded local-only similarity auditing"
---

# Quantitative Modeling Paper

Use this skill for quantitative work that must end in defensible evidence and a
finished document. The workflow is resumable: inspect the workspace first and
continue from the first incomplete stage instead of restarting completed work.

## Preflight Before Execution

Before substantive analysis, modeling, writing, or revision, inspect the request
and supplied files, then tell the user exactly what supplementary information is
still required. Ask only for missing items: task source/data/files; deliverable,
scope, and language; current competition rules/template or an explicit statement
that none exists plus the layout answers needed for writing/PDF; whether the
local static paper library is to be used and its competition/problem scope; the
expected body page count (or an explicit no-cap statement), whether it is a hard
cap, and the review tolerance; literature scope; and, if final similarity
screening is required, the threshold and local corpus. If everything is already
present, say no supplement is needed; if a mandatory item is missing, stop and wait.

Record the checklist, user evidence, and any explicit `not_applicable` reasons in
`analysis/EXECUTION_PREFLIGHT.json`. Keep `status` at `needs_user_input` until
the user has answered and no mandatory item remains. A bare assistant-written
`ready` flag is invalid. The local static paper library remains one reference
for reasoning, argument structure, and prose calibration; it never overrides the
current template/rules or acts as factual or layout authority.

## Operating Principles

- Treat the user's source files and executable outputs as authoritative. Never
  invent a problem constraint, data value, result, citation, file path, or check
  result that is not present in the workspace or returned by a source.
- Keep reference precedence explicit: user/organizer rules and template govern
  layout; source data, code, and results govern facts; benchmark corpora are a
  secondary reference for reasoning and writing moves only.
- Keep a written boundary between what was verified, what is uncertain, and what
  could not be checked. Missing checks are not passes.
- Reuse existing artifacts and user edits. Do not regenerate unrelated code,
  figures, chapters, or references.
- Match the user's template and language; before writing or compiling a paper,
  require a user-confirmed `analysis/FORMAT_AUTHORITY.json`. Without it, analysis,
  modeling, computation, figures, literature, and corpus learning may continue,
  but manuscript drafting, final layout, and PDF compilation must not.
- Learn rhetorical moves from benchmark papers, not their page furniture: TOC,
  cover, page breaks, heading numbering, margins, fonts, and float placement are
  template decisions.
- Do not add a table of contents unless the rules, user, or template require it;
  many 高教社杯 papers omit it, and if it is prohibited or unmentioned, omit it.
- Within the confirmed layout, let body sections flow continuously. Do not use
  `\clearpage`, `\newpage`, `\pagebreak`, enlarged spacing, oversized figures,
  or blank space to stretch a short manuscript; manual page breaks are reserved
  for an explicit template requirement and the boundary before references.
- A requested body length such as 30 pages is a content-depth target, not a
  padding target; if short, add derivation, comparison, validation, mechanism,
  uncertainty, or generalization, never page breaks or whitespace.
- Treat the user's current rules, template, and problem package as the authority.
  Parse them before writing; do not turn a previous competition's section order,
  page limit, anonymity rule, or palette into a universal rule.
- Record rule provenance explicitly. Official current rules, official series,
  regional rules, user templates, corpus observations, and fallback design
  preferences are different evidence classes. A corpus page range never becomes
  a hard page limit, and no universal numeric body length follows from the
  corpus. Public benchmark papers can still establish an advisory maturity band:
  a multi-question body far below the same-type sampled range is a writing-depth
  warning, not a formatting violation. Only the supplied current rule can impose
  a numeric cap.
- When a complex multi-question paper has a supplied 30-page body cap, audit a
  maturity band near 27--30 pages rather than treating 19--21 pages as complete.
  The 90%-of-cap lower edge is a review heuristic, not a universal minimum; it
  exists to trigger a substantive check for missing derivation, comparison,
  validation, mechanism, and generalization.
- Use the neutral default HTTP identity already defined by the bundled tools,
  and the same identity for `robots.txt` checks and page requests. Override it
  with `QUANTITATIVE_MODELING_PAPER_USER_AGENT` when a provider requires one.
- Persist no absolute host path, home-directory name, or username in portable
  reports. A self-check report identifies its tree by `.` and the skill directory
  name, not by the machine it ran on.
- Treat encoded legacy-vendor terms in the self-check and paper-quality tools as
  internal audit needles, not runtime dependencies. Preserve their detection
  coverage when refactoring; do not remove a check merely to make a text scan
  look clean.
- Resolve every referenced script and template path before using it. Detect
  `python`, `python3`, or `py`; detect `xelatex`, `bibtex`, and `bibtexu`; degrade
  explicitly when a required tool is absent.
- Keep model claims falsifiable. Every capability should have an observable check
  and an evidence file or command.
- Repair only concrete failures. A warning, stylistic preference, file-size proxy,
  or unavailable tool is not evidence that the science is wrong.
- A verified bibliography record proves existence, not support for every
  sentence. Keep a separate citation-claim ledger with source scope and locator.
- Learn from public benchmark papers only through lawful, rate-limited access and
  abstract rhetorical moves. Never put full papers or page images into the chat
  context, and never copy distinctive prose, examples, or visual arrangements.
- Treat local similarity screening as a transparent diagnostic. It must run only
  on local files and must never call or upload to an external plagiarism service.
  The threshold is mandatory, user-supplied, and stored in the report; never
  choose a default or change it after seeing the result.
- Do not infer a universal template from one outstanding paper. A learned move
  becomes reusable only after comparison across at least three works from the
  same problem or at least two distinct problem types. Label a single-source
  observation as provisional.
- Treat an assumption as a scientific simplification, not a process declaration.
  A key assumption should state its evidence, effect on the model or conclusion,
  and expected bias or valid regime. Short lists are acceptable when the items
  are genuinely simple; workflow words such as "traceable", "auditable", or
  "quality gate" do not explain why the simplification is defensible.
- Require an abstract-level thesis and cross-question synthesis. Sequential
  "Problem 1, Problem 2" paragraphs are allowed when each paragraph explains a
  new mechanism, comparison, consequence, and boundary rather than only listing
  steps and outputs.
- Body text carries no bold emphasis: no `\textbf`, `\bfseries`, or `{\bf ...}`;
  use sectioning, equations, tables, figure annotation, and an answer-first lead
  sentence. `\mathbf`/`\bm` on vectors is notation, not emphasis; keep one to
  three decisive abstract values only where the template permits emphasis, and
  record a blanket prohibition as `not_applicable`.
- Keep the abstract readable: body-sized or slightly smaller type, never 5-hao
  compressed to force a long abstract onto one page.
- For multi-question papers, expect one technical-route figure that shows
  dependency and feedback across data, model, solution, settlement, and
  validation; it is evidence, not decoration.
- Scan paragraph openings for repeated formulaic contrasts such as
  "不是……而是……", "并非……而是……", and equivalent fillers. Scientific contrast is
  allowed, but repeated rhetorical skeletons make the paper read like generated
  solution commentary. State the mechanism, criterion, or result directly.
- Include model generalization when the paper claims a reusable modeling
  structure. State which state equations, information sets, settlement rules, and
  counterfactual designs transfer, and which new constraints or unidentifiable
  parameters must be rebuilt for another problem.

## Paper Shape Rule

Read `references/paper-shape.md`; its constraints are hard checks: one-page
restatement; at most six short assumption bullets; one model section per question;
answer-first result subsections; no body bold; at least three chart types once
there are three figures; and a final validation then generalization pair.
Validation names a per-question experiment and reports its result, not a
strengths list; generalization states what transfers and what must be rebuilt.

## Math Worklog Rule

Read `references/math-worklog.md` and maintain `work/MATH_WORKLOG.md` during
modeling and implementation. It is agent-facing, append-only, and never part of
the paper. Each `MW-` entry records the equation implemented, the discretization,
the code location (`path/file.py:line`), the decisive intermediate value, the
check and result, a status, and a revision when suspect or refuted. Read it first
after a context compaction or restart, and before editing code, to recover state
and relocate the wrong step. Never delete a wrong entry; append the correction.

## Stage Routing

Read only the reference needed for the current stage.

| Stage | Trigger | Required reference | Exit evidence |
|---|---|---|---|
| 0. Intake and rules | New or resumed project | `references/artifact-contract.md`, `references/gate-integration.md`, `references/structure-selector.md`, `assets/PROBLEM_TYPE_CATALOG.json` | ready `analysis/EXECUTION_PREFLIGHT.json`, `PROJECT_STATE.json` with gate profile, `inputs/SOURCES.json`, source-ranked requirements, `FORMAT_AUTHORITY.json` (blocked or confirmed), problem type, structure plan |
| 1. Problem formulation | Problem statement is available | `references/analysis.md`, `references/problem-formulation.md` | `PROBLEM_FORMULATION.md`, `analysis/PROBLEM_ANALYSIS.md`, facts and capability inputs |
| 2. Modeling | Analysis passes | `references/modeling.md`, `references/math-worklog.md` | `model/MODELING_REPORT.md`, `model/MODEL_CONTRACT.json`, `work/MATH_WORKLOG.md` with a verified entry |
| 3. Implementation | Model contract passes | `references/coding.md`, `references/math-worklog.md` | reproducible code, updated `work/MATH_WORKLOG.md`, `RESULTS.json`, `RESULTS.md`, capability audit |
| 4. Figures | Results exist | `references/figures.md`, `references/route-diagram.md` | figure files, semantic schema-2 `FIGURES.json`, varied chart types, declared diagram layouts with rationale, contrast-checked palette, measured geometry audit, `FIGURE_REPORT.md` |
| 5. Writing | Preflight is ready, results/figures exist, and the user has confirmed `FORMAT_AUTHORITY.json` | `references/writing.md`, `references/paper-shape.md`, `references/gate-integration.md` | manuscript that passes the paper-shape checks, `paper/CLAIM_TRACE.json`, and fresh math-proof/cross/rubric/repair verdicts with repair evidence |
| Literature | Any citation is needed | `references/literature.md` | verified ledger, `references/CITATION_CLAIMS.jsonl`, and `references/LITERATURE_AUDIT.json` |
| 6. Compilation | Source is complete, and the user has confirmed `FORMAT_AUTHORITY.json` | `references/compilation.md`, `references/page-layout.md`, `references/gate-integration.md` | final PDF, compile report, page-layout audit, and fresh format/verify verdicts |
| 7. Similarity screening | Final PDF and local corpus exist | `references/plagiarism-screening.md`, `references/gate-integration.md` | explicit user threshold, local similarity audit, and delivery verdict |
| Final review | Before reporting completion | `references/review-gates.md`, `references/gate-integration.md` | fresh workflow/gate checks, structure, figures, literature, similarity, and self-check receipts |
| Benchmark learning | User requests learning from public reports/papers | `references/source-learning.md`, `references/benchmark-task-mapping.md` | source registry, request log, `CORPUS_NOTES.md`, `BENCHMARK_TASK_MAP.md`, copyright/context limits |
| Visual-assisted corpus reading | OCR misses charts, tables, formulas, or diagrams | `references/visual-assisted-reading.md` | bounded local page pack and structured visual notes |

If a legacy or user workspace uses different paths, map it explicitly in
`PROJECT_STATE.json`; do not silently mix two layouts.

At intake, ask the user for the current template or organizer rules before any
writing. If the user does not answer or supply them, keep
`analysis/FORMAT_AUTHORITY.json` blocked and continue only the evidence stages.

## Integrated Gate Workflow

Keep the established stages and add review inside them. In the default
`integrated` profile, the writing stage adds Z3/Z4 review (`mathproof`, `cross`,
`rubric`, `repair`); compilation adds Z5 (`format`, `verify`); similarity adds
`delivery`. `legacy` keeps the original 0.7.1 checks for old workspaces.

Read-only gates write `audit/verdicts/<gate>.json` with relative input paths,
SHA-256 hashes, check evidence, issues, and status. A changed input invalidates
its old verdict. Only scoped repair edits the manuscript and appends to
`audit/REPAIR_LEDGER.jsonl`. Use full review first and incremental recheck after
targeted repair. The 0.7.1 literature gate remains the default; expanded
claim-support classification is documented only as an optional future design.

## Standard Workspace

The bundled initializer creates:

```text
inputs/
analysis/
model/
code/
figures/
references/
paper/
  sections/
work/MATH_WORKLOG.md
audit/
PROJECT_STATE.json
```

These are defaults, not a reason to move user files. Preserve an existing layout
when it is coherent and document any mapping.

## Tools

Resolve `<skill-root>` to the directory containing this file. Run the scripts with
the detected Python interpreter and absolute paths.

```text
python <skill-root>/scripts/init_project.py --root <workspace> --title "<title>"
python <skill-root>/scripts/requirements_parser.py --source <official-rules> --source-class official_current --out <workspace>/analysis/COMPETITION_REQUIREMENTS.json
python <skill-root>/scripts/paper_structure.py plan --problem-type <generic-type> --question-count <n> --requirements <workspace>/analysis/COMPETITION_REQUIREMENTS.json --out <workspace>/PAPER_STRUCTURE_PLAN.md
python <skill-root>/scripts/corpus_curator.py --index-url <public-index> --out <workspace>/references/benchmark-corpus --competition "<competition>" --year <year> --problem A --max-papers 3 --visual-pages 0
python <skill-root>/scripts/problem_formulation_check.py --input <workspace>/PROBLEM_FORMULATION.md --report <workspace>/audit/PROBLEM_FORMULATION_AUDIT.md --strict
python <skill-root>/scripts/workflow_check.py --root <workspace> --stage analysis
python <skill-root>/scripts/gate_check.py --root <workspace> --gate all
python <skill-root>/scripts/literature_gate.py search "<query>" --ledger <workspace>/references/literature.jsonl
python <skill-root>/scripts/literature_gate.py doi "10.xxxx/xxxxx" --ledger <workspace>/references/literature.jsonl
python <skill-root>/scripts/literature_gate.py audit --ledger <workspace>/references/literature.jsonl --claims <workspace>/references/CITATION_CLAIMS.jsonl --bib <workspace>/paper/references.bib --paper <workspace>/paper --online required --strict
python <skill-root>/scripts/figure_style.py audit --root <workspace> --strict
python <skill-root>/scripts/page_layout_check.py --root <workspace> --strict
python <skill-root>/scripts/paper_typography_check.py --root <workspace> --strict
python <skill-root>/scripts/paper_structure.py audit --input <workspace>/paper/main.pdf --problem-type <generic-type> --requirements <workspace>/analysis/COMPETITION_REQUIREMENTS.json --benchmark <skill-root>/assets/PAPER_STRUCTURE_BENCHMARKS.json --out <workspace>/audit/PAPER_STRUCTURE_AUDIT.json --report <workspace>/audit/PAPER_STRUCTURE_AUDIT.md --strict
python <skill-root>/scripts/paper_quality_audit.py --candidate <workspace>/paper/main.tex --reference <benchmark-paper> --report <workspace>/audit/PAPER_QUALITY_AUDIT.md --strict
python <skill-root>/scripts/plagiarism_check.py --candidate <workspace>/paper/main.pdf --references <local-reference-corpus> --threshold-percent <user-specified-value> --report <workspace>/references/SIMILARITY_AUDIT.json
python <skill-root>/scripts/skill_manifest.py --root <skill-root>
python <skill-root>/scripts/self_check.py --root <skill-root>
```

For `corpus_curator.py`, pass the competition name explicitly and keep each
competition in its own corpus directory. Use at least the default two-second
delay. Increase it when the site asks for slower access. Cache only public
pages, keep the request log, and stop on login/CAPTCHA/paywall/license
ambiguity. Visual page files are for local OCR only; do not call image viewing
in the writing conversation.

Do not skip a tool because its path is inconvenient. Locate it from the skill
root. If a bundled tool is genuinely missing or corrupt, report that as a skill
defect and repair the skill before claiming the workflow is complete.

## Evidence Chain

Maintain this chain without gaps:

```text
source text/data
  -> extracted competition rule or requirement
  -> extracted fact or observation
  -> model definition
  -> executable implementation
  -> result artifact
  -> figure/table
  -> manuscript statement
  -> audit receipt
```

Every format rule must point to a line/page in a user-supplied rule or template,
or be marked unresolved. A generic convention is not evidence of an official
rule. If the PDF format, anonymity, page limit, font, color, or figure rule is not
found, report it as unresolved instead of declaring compliance.

## Format Authority Gate

`analysis/FORMAT_AUTHORITY.json` starts as `blocked`. It may become `confirmed`
only after the user either answers the concrete format questions recorded in
`unresolved_fields`, or supplies the current template and/or official organizer
rules that resolve them. `confirmed_by` must be `user`; `assistant`, `model`, or
`system` never counts. A status flag without a non-empty user answer or a
non-empty template/rule file is invalid.

While blocked, continue problem analysis, modeling, implementation, evidence
computation, literature verification, and competition-isolated corpus learning.
Do not draft the paper, finalize figure/table layout, compile a submission PDF,
or claim layout compliance. Ask the user only for the unresolved fields that
matter to the current paper: page size and margins, font and heading hierarchy,
table of contents, page breaks and page limit, anonymity, submission format,
emphasis policy, and figure/table placement. Never infer these from benchmark
papers.

## Problem Formulation Rule

Complete `PROBLEM_FORMULATION.md` before the modeling contract or prose:

- identify the obvious calculation or naïve answer;
- state the concrete conflict, gap, or failure mode;
- define the decision object and observable criterion;
- decompose by mechanism, constraint, observable, or decision change;
- record at least one credible alternative or baseline;
- state what result would falsify the claim;
- bound the applicable regime and expected bias direction.

Read `references/problem-formulation.md`. Run
`problem_formulation_check.py` as a diagnostic, then manually verify that each
move contains a real quantity, condition, or decision. Do not satisfy the checker
with generic phrases.

## Adaptive Structure Rule

Read `references/structure-selector.md` and complete
`PAPER_STRUCTURE_PLAN.md`. Classify the problem with
`assets/PROBLEM_TYPE_CATALOG.json`, then use `paper_structure.py plan` as a first
draft. User-supplied rules and templates always come first. Choose section
emphasis by problem type: mechanism, prediction, optimization, evaluation,
design/control, statistical inference, inverse estimation, network simulation,
or a documented mixture. Do not force every paper into one fixed chapter
sequence.

After the PDF exists, profile its authoritative page segments and argument roles
with `paper_structure.py audit`. Compare it with the same-type corpus benchmark
only as a maturity diagnostic. The page limit comes from the parsed current
rules; the corpus profile does not define one. A short body is not automatically
wrong, but if it is far below the observed same-type range, inspect whether
derivation, comparison, validation, mechanism, and boundary discussion were
compressed into result reporting.

After benchmark comparison, record a task map before drafting: task, decision or
criterion, model increment, rhetoric move, evidence, and transferable operation.
Use `assets/BENCHMARK_TASK_MAP.md`. Do not copy a section order or paragraph
pattern merely because an award-winning paper used it.

For each quantitative statement in the manuscript, be able to point to a source
value or a result key. For each citation, be able to point to a database record,
persistent identifier, raw retrieval response, its hash, and a claim locator that
actually supports the sentence.

## Literature Rule

Never write a reference from memory. Search or resolve it through
`literature_gate.py`, keep the raw provider response, and cite only records that
match the final bibliography. Then add one `CITATION_CLAIMS.jsonl` row per cited
claim with `citation_key`, the exact `claim_text` written in the paper, a
`locator`, the inspected `source_scope`, a support note, and status. A final paper
must pass:

```text
literature_gate.py audit --online required --strict --claims <workspace>/references/CITATION_CLAIMS.jsonl
```

If the manuscript contains no citation keys and makes no external publication
claim, record literature verification as `not_applicable` with
`workflow_check.py --allow-no-literature`; never label the empty audit as passed.
The override does not waive BibTeX or strict verification once any `\cite`
command appears.

If the network or a database is unavailable, the literature gate must remain
unresolved and the final academic paper is not ready for submission. Do not
replace an unresolved source with a plausible-looking citation.
Strict mode also fails when a cited key has no claim row or when a claim's text
cannot be located in the manuscript sources.

## Similarity Rule

Read `references/plagiarism-screening.md` before submission. The user must
supply the similarity threshold explicitly; there is no default. Run the local
corpus gate against the final PDF, store the report at
`references/SIMILARITY_AUDIT.json`, and apply the threshold to both corpus-wide
and single-source overlap. Internal repetition is reported separately as a
warning. This stage is strictly local: never call, upload to, or query external
plagiarism software. If the corpus, PDF text layer, or threshold is missing, the
gate is unavailable and the paper is not ready for a complete submission report.

## Paper Rhetoric Rule

Read `references/paper-rhetoric.md` before revising an abstract, assumption
section, or model-justification paragraph. A manuscript is not a polished run
log. Before the abstract, name the central technical proposition that unifies
the questions. Before an equation, justify the modeling reduction. Around every
decisive number, state the comparison, mechanism, consequence, and boundary.

Do not use length as a proxy for depth. If a section only narrates what was run,
replace the step narration with a modeling decision and its scientific reason.
Write in the voice of a researcher explaining a decision and its evidence, not
an assistant describing its own workflow.

## Appendix Rhetoric Rule

Read the appendix guidance in `references/paper-rhetoric.md` and
`references/writing.md`. An academic code appendix is a reproducibility record,
not an audit trail or instruction manual for future authors. State the computing
environment and dependencies briefly, organize material by paper question or
mathematical function, and include only data, code, outputs, or supplemental
results that help a reader reproduce or check the work.

Do not register `audit/`, compile reports, similarity reports, workflow-check
receipts, internal quality gates, or AI-process logs in the paper unless the
current competition explicitly requires them. Do not add sentences such as
`if later work needs ...`, `do not cite from memory`, or `use the result file as
evidence`; those are author instructions, not research content. Replace them
with what the data or code actually does, what output it produces, and what
limitation remains.

## Visual Evidence Rule

Read `references/figures.md` and `references/competition-style.md`. There is no
universal competition RGB palette or chart-tool mandate. The supplied template
is authoritative; otherwise the bundled print-safe palette is a fallback.
Every schema-2 figure record must declare `argument_role`, `chart_type`,
`supported_claim`, `manuscript_section`, `comparison`, `data_keys`, and `tool`.
The figure audit checks both print accessibility and whether the visual has an
argumentative job. Plot-style PASS alone is not visual-evidence PASS.

Figures must not be monotone: with three or more figures use at least three
`chart_type` values and keep any single type at or below 60%. Series hues must
differ: palette and `series_colors` stay at or above CIELAB deltaE 12, and a
diagram accent at or above deltaE 15 from its tint. Flowcharts declare
`diagram_style` (`mono`, `plain`, or `modern`) and never reuse near-identical or
rainbow colors for different process roles.

Non-data figures also declare `diagram_layout` and `layout_rationale`; the layout
must fit `argument_role` (`problem_framing` is never a bare pipeline,
`solution_convergence` is only a `loop`, and two diagrams use two layouts).
Reference diagrams come from a configurable folder (default
`figures/diagram_templates/`; also `--dir`, `QMP_DIAGRAM_TEMPLATES`,
`STYLE.json`/`FIGURES.json` `diagram_templates`). Declaration is not measurement:
run `python <skill-root>/scripts/diagram_kit.py geometry --root <workspace>
--strict` and treat clipping, text overlap, cross-panel intrusion,
legend-over-data, annotation-over-curve, and axis-label collisions as blocking;
see `references/route-diagram.md`.

## Completion

Before saying the work is complete:

0. Confirm `analysis/FORMAT_AUTHORITY.json` is `confirmed` by the user with real
   evidence. A blocked authority permits analysis, modeling, and computation,
   but not a manuscript or submission PDF.
1. Confirm `analysis/EXECUTION_PREFLIGHT.json` is ready with user evidence,
   then run the applicable `workflow_check.py` stage checks and `gate_check.py`
   for integrated workspaces; confirm `work/MATH_WORKLOG.md` has a verified entry
   bound by the Z3 verdict. Skipped or unavailable checks are not passes.
2. Confirm `COMPETITION_REQUIREMENTS.json` distinguishes confirmed rules from
   unresolved rules and that `PAPER_STRUCTURE_PLAN.md` follows the supplied
   template where one exists.
3. Run `problem_formulation_check.py` and manually inspect the question ladder.
4. Confirm TOC and manual page breaks follow the supplied rules; run the
   writing-stage check and revise unnecessary TOC or body page padding before
   the first layout review. Then run `page_layout_check.py --strict` (no
   half-empty page or internal float void) and `paper_typography_check.py
   --strict` (title present, abstract font matches body); any failure blocks.
5. Run `paper_structure.py audit` immediately after the first PDF draft, then
   revise structure and run it again after final compilation.
6. Run `paper_quality_audit.py` after drafting and after final compilation.
7. A score below 68, missing result interpretation, weak assumptions, a
   question-by-question abstract without cross-question synthesis, or internal
   workflow language triggers revision; structural completeness is not writing
   quality.
   The same revision trigger applies to author-directed process instructions and
   internal audit/build file registries in the appendix.
8. Run the strict online literature gate when the paper contains references.
9. Run `plagiarism_check.py` on the final PDF with the user's explicit threshold
   and a local reference corpus; confirm both external metrics are within that
   threshold and the report hash matches the final PDF.
10. Confirm every supplied page, format, anonymity, and palette rule is linked to
   its source class; never report a corpus observation as an official rule.
11. Confirm the PDF or document is newer than its active sources.
12. Report the actual output paths, checks that passed, checks unavailable, and
   unresolved limitations.
13. Confirm the paper shape checks pass, a readable abstract, an overall
   technical route for multi-question work, and no repeated contrast templates.
14. Confirm the appendix is a clean reproducibility record: environment and
   dependencies stated, code grouped by question, and no audit files, build
   reports, workflow instructions, or future-author directives.

Read `references/review-gates.md` and `references/gate-integration.md` before
the final status report.

For visual style, read `references/competition-style.md`. The official competition
or user template is authoritative; the bundled palette is a print-safe fallback,
not a claim that every competition mandates the same colors.

If any benchmark corpus was used, read `references/source-learning.md`, verify the
request policy, competition classification, and source registry, and state which
learned moves were abstracted. Keep competitions isolated; never merge their
writing observations into one style rule set, and never use a paper corpus as a
layout authority. Do not claim to have inspected a paper that was not locally
cached or OCR'd.

For argument and prose quality, read `references/paper-rhetoric.md`,
`references/writing-playbook.md`, and `references/writing-rubric.md`. Complete
`assets/BENCHMARK_TASK_MAP.md` when a benchmark corpus is used, then complete
`assets/PAPER_ARGUMENT_PLAN.md` before drafting. The goal is not to add length or
keywords; it is to make model choices, mechanisms, comparisons, and boundaries
visible.

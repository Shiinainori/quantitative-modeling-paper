---
name: quantitative-modeling-paper-v0-5
description: Build, write, and audit an end-to-end quantitative modeling paper with source-ranked competition rules, portable self-checks, neutral configurable HTTP identity, a generic problem-type catalog, corpus-derived structure benchmarks, argument-role page auditing, semantic figure evidence checks, dynamic problem formulation, multi-paper rhetorical calibration, assumption rationale, abstract thesis development, evidence traceability, mechanism interpretation, sensitivity analysis, existence-and-claim verified literature, responsible benchmark learning, and PDF compliance checks. Use whenever the user asks for 数学建模、统计建模、数据分析竞赛、课程设计、科研复现、竞赛论文、建模报告、结果图表、论文质量改进、优秀论文学习、官方论文爬取分析、LaTeX 论文 or wants to continue, repair, or rewrite an existing modeling-paper workspace, even if they do not name this skill explicitly.
metadata:
  author: "椎名祈り"
  version: "0.5.1"
  writing_focus: "portable and independent runtime configuration, problem-type structure planning, source-bound rules, mature body architecture, semantic visual evidence, scientific assumptions, and verified literature"
---

# Quantitative Modeling Paper

Use this skill for quantitative work that must end in defensible evidence and a
finished document. The workflow is resumable: inspect the workspace first and
continue from the first incomplete stage instead of restarting completed work.

## Operating Principles

- Treat the user's source files and executable outputs as authoritative. Never
  invent a problem constraint, data value, result, citation, file path, or check
  result that is not present in the workspace or returned by a source.
- Keep a written boundary between what was verified, what is uncertain, and what
  could not be checked. Missing checks are not passes.
- Reuse existing artifacts and user edits. Do not regenerate unrelated code,
  figures, chapters, or references.
- Match the user's competition template and language. If no template is supplied,
  use a plain portable layout and record that choice.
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
- Use the neutral default HTTP identity defined by the bundled tools, and use the
  same identity for `robots.txt` checks and page requests. Override crawling and
  literature clients with `QUANTITATIVE_MODELING_PAPER_USER_AGENT` when a user or
  provider requires a different identifiable identity.
- Persist no absolute host path, home-directory name, or username in portable
  reports. A self-check report identifies its tree by `.` and the skill directory
  name, not by the machine it ran on.
- Treat encoded legacy-vendor terms in audit tools as detection rules, not
  runtime dependencies. Preserve their coverage when refactoring.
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

## Stage Routing

Read only the reference needed for the current stage.

| Stage | Trigger | Required reference | Exit evidence |
|---|---|---|---|
| 0. Intake and rules | New or resumed project | `references/artifact-contract.md`, `references/structure-selector.md`, `assets/PROBLEM_TYPE_CATALOG.json` | `PROJECT_STATE.json`, `inputs/SOURCES.json`, source-ranked `analysis/COMPETITION_REQUIREMENTS.json`, `analysis/PROBLEM_TYPE.json`, generated `PAPER_STRUCTURE_PLAN.md` |
| 1. Problem formulation | Problem statement is available | `references/analysis.md`, `references/problem-formulation.md` | `PROBLEM_FORMULATION.md`, `analysis/PROBLEM_ANALYSIS.md`, facts and capability inputs |
| 2. Modeling | Analysis passes | `references/modeling.md` | `model/MODELING_REPORT.md`, `model/MODEL_CONTRACT.json` |
| 3. Implementation | Model contract passes | `references/coding.md` | reproducible code, `RESULTS.json`, `RESULTS.md`, capability audit |
| 4. Figures | Results exist | `references/figures.md` | figure files, semantic schema-2 `FIGURES.json`, `FIGURE_REPORT.md` |
| 5. Writing | Results and figures exist | `references/writing.md` | `paper/main.tex`, section sources |
| Literature | Any citation is needed | `references/literature.md` | verified ledger, `references/CITATION_CLAIMS.jsonl`, and `references/LITERATURE_AUDIT.json` |
| 6. Compilation | Source is complete | `references/compilation.md` | `paper/main.pdf`, `paper/COMPILE_REPORT.md` |
| Final review | Before reporting completion | `references/review-gates.md` | fresh workflow, structure audit, figure audit, literature audit, and self-check receipts |
| Benchmark learning | User requests learning from public reports/papers | `references/source-learning.md`, `references/benchmark-task-mapping.md` | source registry, request log, `CORPUS_NOTES.md`, `BENCHMARK_TASK_MAP.md`, copyright/context limits |
| Visual-assisted corpus reading | OCR misses charts, tables, formulas, or diagrams | `references/visual-assisted-reading.md` | bounded local page pack and structured visual notes |

If a legacy or user workspace uses different paths, map it explicitly in
`PROJECT_STATE.json`; do not silently mix two layouts.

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
python <skill-root>/scripts/corpus_curator.py --index-url <public-index> --out <workspace>/references/benchmark-corpus --year <year> --problem A --max-papers 3 --visual-pages 0
python <skill-root>/scripts/problem_formulation_check.py --input <workspace>/PROBLEM_FORMULATION.md --report <workspace>/audit/PROBLEM_FORMULATION_AUDIT.md --strict
python <skill-root>/scripts/workflow_check.py --root <workspace> --stage analysis
python <skill-root>/scripts/literature_gate.py search "<query>" --ledger <workspace>/references/literature.jsonl
python <skill-root>/scripts/literature_gate.py doi "10.xxxx/xxxxx" --ledger <workspace>/references/literature.jsonl
python <skill-root>/scripts/literature_gate.py audit --ledger <workspace>/references/literature.jsonl --claims <workspace>/references/CITATION_CLAIMS.jsonl --bib <workspace>/paper/references.bib --paper <workspace>/paper --online required --strict
python <skill-root>/scripts/figure_style.py audit --root <workspace> --strict
python <skill-root>/scripts/paper_structure.py audit --input <workspace>/paper/main.pdf --problem-type <generic-type> --requirements <workspace>/analysis/COMPETITION_REQUIREMENTS.json --benchmark <skill-root>/assets/PAPER_STRUCTURE_BENCHMARKS.json --out <workspace>/audit/PAPER_STRUCTURE_AUDIT.json --report <workspace>/audit/PAPER_STRUCTURE_AUDIT.md --strict
python <skill-root>/scripts/paper_quality_audit.py --candidate <workspace>/paper/main.tex --reference <benchmark-paper> --report <workspace>/audit/PAPER_QUALITY_AUDIT.md --strict
python <skill-root>/scripts/self_check.py --root <skill-root>
```

For `corpus_curator.py`, use at least the default two-second delay. Increase it
when the site asks for slower access. Cache only public pages, keep the request
log, and stop on login/CAPTCHA/paywall/license ambiguity. Visual page files are
for local OCR only; do not call image viewing in the writing conversation.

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

If the network or a database is unavailable, the literature gate must remain
unresolved and the final academic paper is not ready for submission. Do not
replace an unresolved source with a plausible-looking citation.
Strict mode also fails when a cited key has no claim row or when a claim's text
cannot be located in the manuscript sources.

## Paper Rhetoric Rule

Read `references/paper-rhetoric.md` before revising an abstract, assumption
section, or model-justification paragraph. A manuscript is not a polished run
log. Before the abstract, name the central technical proposition that unifies
the questions. Before an equation, justify the modeling reduction. Around every
decisive number, state the comparison, mechanism, consequence, and boundary.

Do not use length as a proxy for depth. If a section only narrates what was run,
replace the step narration with a modeling decision and its scientific reason.

## Visual Evidence Rule

Read `references/figures.md` and `references/competition-style.md`. There is no
universal competition RGB palette or chart-tool mandate. The supplied template
is authoritative; otherwise the bundled print-safe palette is a fallback.
Every schema-2 figure record must declare `argument_role`, `chart_type`,
`supported_claim`, `manuscript_section`, `comparison`, `data_keys`, and `tool`.
The figure audit checks both print accessibility and whether the visual has an
argumentative job. Plot-style PASS alone is not visual-evidence PASS.

## Completion

Before saying the work is complete:

1. Run the applicable `workflow_check.py` stage checks.
2. Confirm `COMPETITION_REQUIREMENTS.json` distinguishes confirmed rules from
   unresolved rules and that `PAPER_STRUCTURE_PLAN.md` follows the supplied
   template where one exists.
3. Run `problem_formulation_check.py` and manually inspect the question ladder.
4. Run `paper_structure.py audit` immediately after the first PDF draft, then
   revise structure and run it again after final compilation.
5. Run `paper_quality_audit.py` after drafting and after final compilation.
6. A score below 68, missing result interpretation, weak assumptions, a
   question-by-question abstract without cross-question synthesis, or internal
   workflow language triggers revision; structural completeness is not writing
   quality.
7. Run the strict online literature gate when the paper contains references.
8. Confirm every supplied page, format, anonymity, and palette rule is linked to
   its source class; never report a corpus observation as an official rule.
9. Confirm the PDF or document is newer than its active sources.
10. Report the actual output paths, checks that passed, checks unavailable, and
   unresolved limitations.

Read `references/review-gates.md` before the final status report.

For visual style, read `references/competition-style.md`. The official competition
or user template is authoritative; the bundled palette is a print-safe fallback,
not a claim that every competition mandates the same colors.

If any benchmark corpus was used, read `references/source-learning.md`, verify the
request policy and source registry, and state which learned moves were abstracted.
Do not claim to have inspected a paper that was not locally cached or OCR'd.

For argument and prose quality, read `references/paper-rhetoric.md`,
`references/writing-playbook.md`, and `references/writing-rubric.md`. Complete
`assets/BENCHMARK_TASK_MAP.md` when a benchmark corpus is used, then complete
`assets/PAPER_ARGUMENT_PLAN.md` before drafting. The goal is not to add length or
keywords; it is to make model choices, mechanisms, comparisons, and boundaries
visible.

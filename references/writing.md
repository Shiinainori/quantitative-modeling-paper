# Stage 5: Manuscript Writing

## Goal

Write a manuscript whose statements are supported by the analysis, model, code,
results, figures, and verified literature already present in the workspace.

Read `references/competition-style.md` before formatting headings, text colors,
icons, or visual emphasis. The official template always wins over the fallback.
Read `references/structure-selector.md` and complete `PAPER_STRUCTURE_PLAN.md`.
Read `references/problem-formulation.md` and complete `PROBLEM_FORMULATION.md`.
Read `references/writing-playbook.md` and complete
`assets/PAPER_ARGUMENT_PLAN.md` before drafting prose.
Read `references/evidence-to-prose.md` when the draft is numerically correct but
still reads like an artifact report.

## Format Authority Gate

Do not begin manuscript drafting until `analysis/FORMAT_AUTHORITY.json` is
`confirmed` by the user with real evidence. Valid evidence is a non-empty user
answer to the format questions, a non-empty current template file, or non-empty
official organizer rule files. `confirmed_by` must be `user`; the assistant must
never confirm its own layout assumptions.

While the authority is `blocked`, the project may continue analysis, modeling,
implementation, evidence computation, literature verification, and
competition-isolated corpus learning. It may not draft a submission manuscript,
finalize figure/table layout, compile a submission PDF, or claim formatting
compliance.

Ask the user for the current paper's unresolved fields rather than importing
them from a past competition or an exemplary paper: page size and margins,
font and heading hierarchy, table of contents, page breaks and page limit,
anonymity, submission format, emphasis policy, and figure/table placement.

## Source Priority

Use:

1. source problem and data;
2. verified facts and model contract;
3. result artifacts and capability audit;
4. final figures;
5. verified literature records.

Do not introduce a new numerical result, method, constraint, or citation while
writing unless the upstream artifact is updated first.

## Structure

Parse the competition rules with `requirements_parser.py` and adapt to the
supplied template. A quantitative modeling paper often needs the following
elements, but their order and emphasis must follow the problem type and current
competition rules:

- title, abstract, keywords;
- problem restatement and analysis;
- assumptions and notation;
- data processing;
- model for each question;
- solution procedure;
- results and validation;
- sensitivity or robustness;
- model evaluation and limitations;
- references;
- code or data appendix when required.

Use stable, semantic section files under `paper/sections/`. Preserve the user's
template preamble, class, fonts, margins, cover, and citation engine.

### Layout Is Not a Rhetorical Move

Benchmark papers may be read for argument order, evidence use, and academic
prose. Do not infer their table of contents, cover, chapter page breaks, heading
numbering, margins, fonts, or figure placement as competition requirements.

- Add a table of contents only when the current rules, user instruction, or
  supplied template explicitly requires it. When the rule is silent or forbids
  it, omit the table of contents.
- Let ordinary body sections flow continuously. Do not insert `\clearpage`,
  `\newpage`, or `\pagebreak` between sections unless the template requires it.
- Manual breaks may separate the body from references and the appendix when
  appropriate, but they must not be used to reach a page count.
- Never enlarge spacing, figures, headings, or blank regions to fill a page
  target. A 30-page requirement means roughly 30 pages of substantive academic
  content after normal typesetting. If the continuous draft is shorter, improve
  the derivation, comparison, validation, mechanism, uncertainty, or
  generalization.
- Inspect the PDF for large unexplained gaps, orphaned headings, nearly empty
  pages, and repeated page-bottom whitespace caused by forced breaks.

## Argument First

Do not draft section by section from a generic outline. First define:

- the paper-level thesis;
- the bottleneck of every question;
- the model increment and rejected alternative;
- the decisive evidence;
- the mechanism interpretation;
- the comparison or counterfactual;
- the boundary.

Each question must contribute a new model, criterion, mechanism, or decision, not
just another table of numbers.

## Writing Rules

- Put the actual model and evidence before generic background.
- Explain why the model is appropriate before presenting equations. Use scale
  analysis, dimensionless groups, symmetry, or another explicit justification.
- Write key assumptions as scientific simplifications with evidence, effect, and
  bias direction; do not use workflow or checklist language.
- Keep body text black or near-black on a white page. Do not use colored heading
  blocks, page backgrounds, decorative callouts, emoji, or marketing-style icons.
- Explain what each figure adds, not only what it displays.
- Use the result chain: numeric observation -> comparison -> mechanism ->
  consequence -> boundary.
- Include at least one meaningful baseline, alternate criterion, or
  counterfactual for every major claim.
- Include sensitivity or robustness analysis for parameters that can change
  the conclusion.
- State uncertainty, scope, and failure modes.
- Distinguish observed results from estimates, expectations, and hypotheticals.
- Use citations for external facts, methods, data, and claims that are not derived
  in the paper.
- Do not cite a source merely because it has a relevant title; verify that the
  cited location supports the sentence.
- Do not claim a capability that is marked `fail` or `pending` in the audit.
- Do not put workflow, checker, file-name, or skill terminology in the paper.
- Do not turn the paper into a checklist or artifact report.
- Write mechanism and evidence, not a chronological account of tool use,
  file creation, checking, or repair.

## Editorial Emphasis

After the argument and evidence are stable, add a short emphasis hierarchy when
the supplied rules and template permit it:

- abstract: 1--3 decisive values or one key formula per question;
- assumptions: the consequence or valid regime of an assumption that changes the
  model;
- model: a decisive equation term, constraint, state relation, or information
  boundary;
- results: the main result or comparison that changes the decision;
- validation and evaluation: a failure condition, limitation, transferable
  structure, or conclusion boundary.

Use `\textbf{...}` for the shortest grammatical unit that preserves the claim.
Use `\mathbf`/`\bm` only for a decisive mathematical term. This is not a quota to
bold every section or every number. Never bold whole sentences, paragraphs,
headings, method names, file or workflow terms, or ordinary transition prose. If
the current rule or template prohibits emphasis, record that prohibition and use
sectioning, equation display, and table structure instead.

## Abstract

Write the abstract after the main chapters. Include:

- problem and scope;
- model or method;
- key verified results with units;
- validation or comparison;
- practical conclusion and limitation.

Every number in the abstract must trace to a result key.

For each question, write one coherent paragraph containing:

- the question-specific bottleneck;
- the method or model increment;
- one or two decisive numbers;
- mechanism or comparison explaining why the result matters;
- the relevant boundary.

Also provide a paper-level thesis and a cross-question synthesis. A sequence of
"问题一、问题二" paragraphs is allowed, but each must add a mechanism, criterion,
comparison, decision, or boundary rather than narrating the order of execution.

## Citation Workflow

Before writing `\cite{...}`:

1. create or update a claim that needs external support;
2. search with `literature_gate.py`;
3. inspect the retrieved record and enough abstract/full text to judge support;
4. add the entry to BibTeX;
5. add a claim row to `CITATION_CLAIMS.jsonl` with the exact sentence fragment,
   source scope, locator, and support note;
6. cite the key at the supported sentence.

Never use an unresolved placeholder in a final manuscript. If no source supports
a claim, narrow the claim, derive it in the paper, or remove it.

## Appendix

Treat an appendix as reader-facing scholarly material. Start with one short
paragraph describing the computing environment, core dependencies, and the
contents that follow. Group code and data by question or mathematical function,
keep comments close to non-obvious logic, and identify inputs, outputs, and any
body-relevant supplemental result.

Do not place internal audit directories, compile reports, similarity reports,
workflow receipts, quality-gate output, prompts, chat transcripts, or
future-author instructions in the appendix. If the current competition requires
source code, follow its required font, placement, and completeness rules; that
requirement does not make internal workflow artifacts part of the academic
record.

The appendix passes review when a reader can use it to reproduce or inspect the
reported computations without learning how the author managed the project.

## Readiness Gate

The writing stage passes when:

- every question is covered;
- the model chain is complete;
- all headline results trace to artifacts;
- all figures are referenced and interpreted;
- all citations match the verified ledger;
- every cited key has a passing claim row with a locator;
- the appendix contains no internal audit/build/workflow registry or directive
  aimed at a later author;
- unresolved placeholders are absent;
- the table of contents and body page breaks follow the current rules rather
  than benchmark-paper imitation;
- `paper/CLAIM_TRACE.json` links material claims to paper anchors and
  authoritative model/result/figure/literature evidence;
- integrated workspaces have fresh passing math-proof, cross, rubric, and repair
  verdicts, with any blocking issue resolution recorded in the repair ledger;
- the active source compiles or is ready for final compilation.

Before declaring the writing stage complete, run:

```text
python <skill-root>/scripts/paper_quality_audit.py \
  --candidate <workspace>/paper/main.tex \
  --reference <reference-paper> \
  --report <workspace>/audit/PAPER_QUALITY_AUDIT.md \
  --strict
```

If no reference paper is available, omit `--reference`; the absolute depth and
argument metrics still apply. Fix a low score with substantive reasoning or
evidence, never filler text.

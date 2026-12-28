# Version History

## 0.7.4-beta.2: Title/Abstract Typography Gate and Tighter Float-Page Gating

- Adds `scripts/paper_typography_check.py`, which reads per-character font sizes
  from the compiled PDF and blocks a missing title (no text run at least 1.20x
  the body size above the abstract heading) and an abstract whose dominant size
  differs from the body by more than 8% (for example a 10.5pt abstract in a
  12pt body). Writes `audit/TYPOGRAPHY.json`, is wired into the `compile` stage
  of `workflow_check.py`, and degrades to `unavailable` without `pypdfium2`.
- Tightens `page_layout_check.py`: `half-empty` now means below 39% of the body
  median ink with a structural hole (internal band >= 10% or bottom gap >= 16%),
  and the float-void band drops from 12% to 10%. The 0.7.4-2 table-only float
  pages (36%/31% ink) now fail while a distributed figure page at 40.1% still
  passes. Adds `--structural-bottom`.
- Updates `references/page-layout.md`, `references/compilation.md`,
  `references/writing.md`, `SKILL.md`, and the test suite (148 tests).

## 0.7.4-beta.1: Page-Level Float and Half-Empty Page Audit

- Adds `scripts/page_layout_check.py`, which renders the compiled PDF and
  measures per-page ink density, bottom whitespace, and the longest internal
  all-white band. Source-only checks cannot see these defects: a `[htbp]` float
  pushed to a page foot leaves a fully white strip that looks like ordinary text
  to any grep or LaTeX-source audit.
- Blocks `near-blank`, `half-empty` (under 45% of the body median ink),
  `bottom void` and `internal float void` pages. A page number or running foot
  is excluded from the content span, so a centred page number cannot hide a
  bottom gap. Warnings (45-55% of median, a wide internal band, or large bottom
  whitespace) become blocking under `--strict`.
- Computes the median over body pages only; the default body range ends at the
  page that opens with an `附录`/`Appendix` heading, because code appendices are
  sparser and would bias the threshold. `--body-start`/`--body-end` override it.
- Writes `audit/PAGE_LAYOUT.json` and is wired into the `compile` stage of
  `workflow_check.py`; an unreadable or unrenderable PDF is reported as
  not-applicable rather than silently passing.
- Calibrated on the 0.7.2 and 0.7.3 outputs: the 0.7.3 PDF's pages 5, 9 and 16
  and the 0.7.2 PDF's page 23 are flagged, while normal prose pages and code
  listings are not.
- Adds `references/page-layout.md` and updates `references/compilation.md`,
  `SKILL.md`, and the test suite (140 tests).

## 0.7.4-beta: Diagram Layout System and Measured Figure Geometry

- Replaces the declaration-only diagram check with a layout registry. Every
  diagram/flow/roadmap figure declares `diagram_layout` from a fixed catalogue
  (`pipeline`, `routing-tree`, `swimlane`, `hub-spoke`, `loop`, `layered`,
  `hierarchy`, `matrix`) plus a `layout_rationale`. The layout is checked against
  `argument_role`: `problem_framing` may not be a bare pipeline, and
  `solution_convergence` must be a loop. Two or more diagram figures must use at
  least two distinct layouts, so one five-box pipeline can no longer serve the
  whole paper.
- Adds `references/route-diagram.md`: layout catalogue and selection rule,
  print budgets (20-35 boxes / 4 levels for a route map, 8 nodes / 3 levels for
  other diagrams, labels at most 10 chars x 2 lines), shape and color semantics,
  ten hard rules, and an eight-item post-render self-check.
- Adds configurable diagram template folders. `diagram_kit.py` resolves reference
  diagrams from `--dir`, `QMP_DIAGRAM_TEMPLATES`, `STYLE.json`/`FIGURES.json`
  `diagram_templates`, `figures/diagram_templates/`, and the bundled
  `assets/diagram/templates/`, in that order. No folder is hard-coded, and an
  optional `templates.json` index maps files to layout families.
- Adds `scripts/diagram_kit.py` with three checks: `audit-manifest` (layout
  declaration and role fit), `check-spec` (node/edge connectivity: dangling
  branches, diamonds with fewer than two exits, cycles outside `loop`, label
  length), and `geometry` (renders the figure module, hooks `save()`, and
  measures canvas clipping, text-on-text overlap, cross-panel label intrusion,
  legend-over-data, annotation-over-curve, and axis-label/tick-label collisions).
  `--strict` turns any geometry error into a non-zero exit.
- Wires the layout check into `workflow_check.py` and the figure-style audit, and
  documents the new fields in `references/figures.md` and `SKILL.md`.
- Accepts the prose visual-check aliases `final_font_size` and
  `source_data_consistency` used by earlier 0.7.x manifests, and detects diagram
  figures by `chart_type` (`flow`/`architecture`) even when `kind` is absent, so
  the audit evaluates the skill's own prior outputs instead of failing on naming.
- The approach is adapted from the open-source `NewMathAgent` route-diagram
  workflow (skills/7Route-diagram) and reimplemented for the matplotlib/LaTeX
  pipeline; no source code is copied.

## 0.7.3-beta: Compact Paper Shape, Math Worklog, and Figure Contrast

- Adds `references/paper-shape.md` and writing-stage checks for a judge-facing
  shape: a one-page problem restatement (estimated from visible characters and
  display equations), at most six short assumption bullets, one model section per
  question, and no bold emphasis in body text.
- Fixes the paper ending to model validation then model generalization, with
  per-question validation experiments and result evidence; no other content
  chapter may follow generalization.
- Requires answer-first result subsections and a varied figure set: three or more
  distinct `chart_type` values once a paper has three or more figures, with no
  single type above 60%.
- Adds CIELAB color-distinctness checks. Palette and per-figure `series_colors`
  must stay at or above deltaE 12; a diagram accent must stay at or above deltaE
  15 from its tint. Flow figures declare `diagram_style` and use the diagram
  accent/tint configuration instead of the data-series palette. The
  `morandi-print` preset is adjusted so all data colors remain distinguishable.
- Adds `work/MATH_WORKLOG.md`, an agent-facing append-only derivation record
  (equation, discretization, code anchor, intermediate value, check, status,
  revision) that survives long-context injection or compaction and relocates the
  step that produced a wrong number. It is required at the modeling and
  implementation stages and is a required input of the Z3 math-proof gate.
- Adds `references/math-worklog.md` and an initializer template for the worklog.
- Adds `paper_page_target` to the execution preflight: the user states the
  expected body page count (or an explicit no-cap decision), whether it is a hard
  cap, and the deviation tolerance, so an anomalous body length is reviewed
  against a stated target instead of an inferred one.
- Fixes `gate_check.py` so the legacy gate profile no longer runs the integrated
  execution-preflight checks unconditionally.
- Keeps the 0.7.1 format-authority, layout, literature, similarity, and runtime
  identity behavior unchanged.

## 0.7.2-beta: Preflight and Integrated Z3-Z5 Review Workflow

- Adds `analysis/EXECUTION_PREFLIGHT.json`: before substantive execution the
  assistant must tell the user what supplementary inputs are needed, wait for
  the answer, and record evidence instead of inventing missing facts.
- Retains the established intake, analysis, modeling, implementation, figures,
  writing, compilation, and similarity stages while embedding Z3-Z5 review
  inside them: writing adds math-proof, cross-check, rubric, and repair;
  compilation adds format and verify; similarity adds delivery.
- Adds `paper/CLAIM_TRACE.json`, read-only `audit/verdicts/*.json` receipts with
  relative input hashes, and append-only `audit/REPAIR_LEDGER.jsonl` resolution
  evidence. Full review comes first; targeted repair uses incremental recheck.
- Adds `gate_check.py` and extends `workflow_check.py` with fine-grained gate
  commands while keeping old stage names available. New workspaces default to
  `gate_profile: integrated`; `legacy` preserves the 0.7.1 checks.
- Keeps the local static paper library as one secondary reference for reasoning
  and writing calibration, never as a layout or factual authority.
- Keeps the 0.7.1 zero-memory provider and citation-claim literature gate as the
  default. Finer claim-support classification is documented only as a future
  opt-in option, not implemented as a new blocking gate.
- Publishes the verified stable `v0.7.1` release separately; this beta remains a
  source iteration until its tests and review profile are accepted.

## 0.7.1: User-Confirmed Format Authority, Rule-Governed Layout, and Isolated Corpus Learning

- Adds `analysis/FORMAT_AUTHORITY.json`, which starts as `blocked` and may be
  confirmed only by the user with a non-empty format answer or a non-empty
  current template/organizer-rule file. A bare status flag or assistant-written
  confirmation is invalid.
- Blocks manuscript writing, final figure/table layout, PDF compilation, and
  layout-compliance claims until the authority is confirmed by the user. Problem
  analysis, modeling, implementation, evidence computation, literature
  verification, and corpus learning remain allowed.
- Requires `corpus_curator.py` to record a competition and keeps learned writing
  observations isolated by competition. Every paper record declares
  `learning_scope`, `layout_use: forbidden`, and the current-template rule as the
  only layout authority.
- Separates benchmark writing logic from benchmark page furniture.
- Omits a table of contents unless the current rules, user instruction, or
  template explicitly require it.
- Requires continuous body layout by default and forbids using forced page
  breaks, enlarged spacing, or blank space to manufacture a page count.
- Adds writing-stage checks for rule-driven TOC use and excessive body page
  breaks. The checks fail before compilation when these layout rules are absent.
- Counts forced breaks only inside the manuscript body, so required separators
  for the abstract page, references, and appendix are not misreported as page
  padding.
- Allows a versioned repository checkout label and the installed skill name to
  differ only by their version suffix, so the same source tree validates both
  in its continuity repository and in a correctly named skill directory.
- Keeps the 0.7.0 modeling, literature, similarity, figure, PDF, and runtime
  identity capabilities unchanged.

## 0.7.0: Independent Runtime Identity

This release starts a separately named skill line and preserves the complete
0.6.5 modeling, writing, literature, similarity, figure, PDF, and workflow
capabilities.

- All generated workspace markers and figure headers use
  `quantitative-modeling-paper-v0-7`.
- Crawling and literature verification share a neutral default HTTP identity
  configurable through `QUANTITATIVE_MODELING_PAPER_USER_AGENT`.
- `robots.txt` checks and page requests use the same resolved identity.
- Portable self-check reports record `.` and the skill directory name instead of
  an absolute host path or username.
- Legacy-vendor audit needles are encoded to remove literal ecosystem names
  without reducing self-check or paper-process detection coverage.
- The skill keeps its own assets, references, scripts, tests, and templates; it
  has no dependency on another installed skill directory.

## 0.6.5

Current predecessor: research-narrative prose, clean reproducible appendices,
cap-aware structure maturity, technical-route visuals, readable abstracts,
whole-paper evidence emphasis, formulaic-prose detection, model generalization,
semantic visual evidence, verified literature, and local-only similarity audit.

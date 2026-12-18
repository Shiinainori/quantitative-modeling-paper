# Paper Shape: Compact, Answer-First, Judge-Facing

Read this before drafting or revising a competition manuscript. It converts a
long run-report into a paper a judge can score quickly. The 30-page body target
remains a content-depth target; these rules decide where that depth goes.

## 1. Problem Restatement: One Page Maximum

Restate only what is needed to define the decision: object, given quantities,
constraints, and required outputs. Drop background prose, restatements of the
competition, and re-derivations of supplied formulas. One page is a hard ceiling,
not a suggestion. Put extended background in the problem-analysis artifact, not
in the paper.

`workflow_check.py` estimates the restatement length from visible characters and
display equations. A restatement above roughly 1.15 estimated pages fails.

## 2. Assumptions: Short Bullets

Write assumptions as a bulleted list, at most six items. Each bullet is one
sentence that states the simplification and, where it matters, its effect or
valid regime. Do not write a paragraph per assumption. Do not narrate the
workflow ("traceable", "auditable", "quality gate"); state why the simplification
is scientifically defensible.

`workflow_check.py` requires an `itemize`/`enumerate` block, at most six items,
at most 180 visible characters per item, at most 120 on average, and at most 220
characters of prose outside the list.

## 3. Model Construction: One Question, One Model

For every question, open with its own model section. State the decision object,
the state or criterion, the governing equations, and the solution route for that
question. Do not build one generic model and then apply it five times without
showing what changes per question. Each question must add a mechanism,
criterion, constraint, or decision, not only a new table of numbers.

`workflow_check.py` requires every question-level heading to contain a model
subsection or at least one display equation before the next question.

## 4. Answers First, Figures Carry the Summary

Lead each result subsection with the answer: the decisive value, comparison, or
decision, then one figure or table that carries it. Keep interpretation short:
observation, comparison, mechanism, consequence, boundary. Do not bury the
answer under derivation recap or step narration.

Body text must not use bold emphasis. Use sectioning, equation display, table
structure, and figure annotation instead. `\textbf`, `\bfseries`, and `{\bf ...}`
in body sections fail; the abstract and appendix are out of scope for this rule.

`workflow_check.py` scans body sections after removing the abstract and appendix.

## 5. Figures Must Not Be Monotone

Vary the visual argument: at least three distinct `chart_type` values once the
paper has three or more figures, and no single type above 60% of figures. A
multi-question paper normally needs a mechanism or flow figure, a convergence or
residual figure, a comparison figure, a sensitivity figure, and a result figure.
A page of same-style line charts is a review failure even when each chart is
individually readable.

`workflow_check.py` reads `figures/FIGURES.json` and checks type diversity.

## 6. Figure Color Contrast

Never plot two series in the same or a near-identical color. Colors in one
palette must be separated by a CIELAB deltaE of at least 12; series colors
declared per figure are checked with the same threshold. Keep non-color encoding
(line style, marker, direct label) so the figure survives grayscale printing.

Flowcharts use the diagram configuration, not the data-series palette: declare
`diagram_style` (`mono`, `plain`, or `modern`) and keep accent-to-tint deltaE at
least 15 with at least 3:1 contrast. Do not reuse near-identical hues for
different process roles, and do not fall back to a rainbow palette.

`figure_style.py` rejects a palette whose data colors are too close, a diagram
accent too close to its tint, and per-figure `series_colors` that collide.

## 7. Fixed Ending: Validation, Then Generalization

The paper ends with exactly two content chapters: model validation, then model
generalization. Nothing else follows generalization except references and the
code appendix.

Validation must name, for each question, a concrete experiment and report its
result: hold-out or baseline comparison, residual or conservation check, grid or
step convergence, parameter sweep, or a falsification test. "The model is
reasonable" is not validation.

Generalization states which state equations, information sets, settlement rules,
and counterfactual designs transfer, and which constraints or unidentifiable
parameters must be rebuilt for another problem.

`workflow_check.py` requires the last two content sections to be validation and
generalization in that order, with per-question validation blocks and result
evidence.

## Review Checklist

- Restatement fits one page.
- Assumptions are at most six short bullets.
- Every question has its own model section.
- Each result subsection answers first, then shows the figure or table.
- Body has no bold emphasis.
- At least three chart types across three or more figures.
- Palette and series colors pass the deltaE contrast threshold.
- The paper ends with validation then generalization, and validation reports
  per-question experiments and results.

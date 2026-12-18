# Route Diagrams and Non-Data Figures

Use this note when a paper needs a technical-route map, a per-question flow
chart, a model schematic, or any other figure whose job is to show
**structure**, not data. It supplies (1) a layout catalogue, (2) a selection
rule that ties layout to the figure's argument role, (3) print budgets and
shape semantics, (4) configurable template folders, and (5) the geometry and
connectivity checks that replace "I looked at it once".

## 1. What counts as a flow chart

A flow chart shows a process with **decision, branch, loop, or iteration** —
for example "is the residual below 1%? if not, return to step 3". A straight
`input -> model -> output` chain is not a flow chart; it is one sentence drawn
as three boxes. If the page only needs to say "these steps happen in order",
write the sentence, or use a `pipeline` only when the argument is genuinely a
single chain with no branch and no feedback.

## 2. Layout catalogue

Each layout name describes a distinct reading order. Do not treat them as
cosmetic skins of the same box-and-arrow diagram.

| Layout | Reading order | Typical use |
|---|---|---|
| `pipeline` | one linear chain, no branch, no back edge | pure data-preparation or computation chain with nothing to decide |
| `routing-tree` | start -> shared model -> real decision diamonds -> one column per branch | several sub-questions selected by genuine conditions |
| `swimlane` | parallel columns or lanes, one per sub-question or duty | sub-questions run in parallel with no routing condition |
| `hub-spoke` | one shared core with satellite scenarios | one model serves several scenarios; shared-not-sequential |
| `loop` | explicit calibration/validation cycle with a back edge | parameter fitting, convergence, iterative repair |
| `layered` | bottom-up stack (data / equation / discretization / validation) | mechanism or method stack |
| `hierarchy` | containment or taxonomy, parent-child |指标体系, model decomposition |
| `matrix` | 2x2 or n x m decision grid | two-dimensional tradeoff or scenario selection |

### Selection rule

Pick the layout from the **argument role**, then the figure's actual topology:

| `argument_role` | Allowed layouts | Forbidden |
|---|---|---|
| `problem_framing` | `routing-tree`, `swimlane`, `hub-spoke`, `layered`, `hierarchy`, `matrix` | `pipeline`, `loop` |
| `solution_convergence` | `loop` only | everything else |
| `model_mechanism` | `layered`, `hierarchy`, `matrix`, `pipeline`, `hub-spoke` | `swimlane` |
| `data_audit` | `pipeline`, `swimlane`, `layered`, `matrix`, `routing-tree` | `loop` |
| other roles | any layout | none |

The rule exists because the failure mode is predictable: a paper reuses one
five-box pipeline as "figure 1" for every problem, and it reads as if four
parallel questions were one sequential assembly line. If the four questions
share one model and each adds a scenario, the honest topology is
`routing-tree` or `hub-spoke` plus a `loop` for the validation feedback.

When the paper has two or more diagram figures, at least **two distinct
layouts** must appear; two diagrams that are the same topology do not earn
their space.

## 3. Print budgets

- Route map: **20-35 boxes, at most 4 levels**. Other non-data figures:
  **at most 8 nodes, 3 levels**. If a figure exceeds this, split it by stage or
  sub-question, or move enumerable detail into a table.
- Node label: **at most 10 characters per line and at most 2 lines**. Long
  explanations belong in the body text, not in a box.
- Target the printed column, not a screen canvas. Design at the final width
  (Chinese papers about 160 mm, English about 183 mm) and keep the aspect ratio
  near A4 (W:H about 0.68-0.71) so the figure fills a page instead of becoming a
  thin strip.
- Font size in the rendered PDF at or above 9 pt; the minimum is 8 pt.

## 4. Shape and color semantics

Color and shape carry meaning once and stay stable across the paper. Take the
diagram family (`mono`, `plain`, `modern`) and the accent/tint from
`figures/STYLE.json` -> `diagram`; take series colors from the data palette,
never the reverse.

| Semantic role | Shape |
|---|---|
| input / data | parallelogram |
| process / method | rounded rectangle |
| decision | diamond (amber; never red — red is reserved for failure) |
| output / result | document shape (wavy bottom edge) |
| validation / check | rounded rectangle, distinct hue |
| shared model | rounded rectangle container (the container carries no body text) |
| start / end | capsule |

Rules:

- A labeled node uses a semantic color. Gray is **not** a semantic color; it is
  allowed only on dashed containers, arrows, and guidelines.
- One box holds one fact. If two items sit side by side, split them into two
  boxes instead of stacking them in one.
- No rainbow or jet palette for process roles, and no near-identical hues for
  different roles (the diagram accent/tint must differ by deltaE 15).

## 5. Template folders (configurable, never hard-coded)

Template images are references for **semantic topology and element grammar**,
not pixel masters. A user can add their own reference diagrams to a folder and
the skill will pick them up without any code change.

Resolution order (first path wins, duplicates removed):

1. an explicit `--dir` override passed to `diagram_kit.py templates`;
2. the `QMP_DIAGRAM_TEMPLATES` environment variable (`os.pathsep`-separated);
3. `figures/STYLE.json` -> `diagram_templates` (string or list);
4. `figures/FIGURES.json` -> `diagram_templates` (string or list);
5. `figures/diagram_templates/` inside the workspace;
6. `assets/diagram/templates/` bundled with this skill.

Any entry may use `{root}`, `~`, or environment variables. Relative paths are
resolved against the workspace root.

Recommended drop-in layout:

```text
figures/diagram_templates/
  路由树_示例.png          # rename freely; layout is inferred from the token
  swimlane__four_questions.svg
  templates.json           # optional index, see below
```

Optional index file `templates.json` (recommended when filenames are not
descriptive):

```json
{
  "templates": [
    {"layout": "routing-tree", "file": "route_example.png", "note": "decision diamonds route to four branches"},
    {"layout": "swimlane", "file": "lanes.svg", "note": "four parallel question lanes"}
  ]
}
```

List what the skill can see:

```bash
python <skill-root>/scripts/diagram_kit.py templates --root <workspace>
```

## 6. Hard rules

1. No explanatory narration, legend, footnote, or summary strip inside the
   figure; only node facts and branch labels.
2. A box with parallel items is split into several boxes; a large box is a
   container only.
3. Measure text before drawing: centered horizontally and vertically; if it
   does not fit, widen the box or wrap the line, never overflow.
4. A diamond appears only for a real branch, and each exit carries a real
   label ("是：预热段", "否：全过程"); do not invent a fake decision.
5. Arrows run border to border; never float, cross a solid box, or bend inside
   a box (a container's dashed border is a boundary, not a wall — crossing it is
   allowed).
6. Same level, same width; same row, same height; even spacing; no large empty
   bands.
7. Start/end capsules align to the first/last box center.
8. `routing-tree` input buses must sit at least 8 px below the card bottom with
   a visible >=6 px tap per card, so the bus reads as a brace instead of an
   underline.
9. Font at or above 9 pt; label at most 2 lines.
10. One figure tells one reading path; branches or lanes are parallel, not a
    second main line.

## 7. Post-render self-check (must run, not just look)

1. Every node has an incoming edge unless it is a start; every node has an
   outgoing edge unless it is an end.
2. Every decision diamond has at least two exits.
3. No text leaves the canvas, and no text overlaps another text by more than
   30% of the smaller box.
4. No panel's label intrudes into a neighboring panel (a right-axis ylabel
   sliding into the left panel is the classic failure).
5. No legend sits on top of a data curve; no annotation crosses a curve.
6. No axis label touches its own tick labels.
7. Diamond text occupies at most about 62% of the diamond width.
8. Arrowheads do not eat the shaft (leave at least 1.8x the head length as
   shaft).

Automated entry points:

```bash
python <skill-root>/scripts/diagram_kit.py audit-manifest --root <workspace>
python <skill-root>/scripts/diagram_kit.py check-spec figures/diagram_specs/<id>.json
python <skill-root>/scripts/diagram_kit.py geometry --root <workspace> --strict
```

`geometry` imports the workspace figure module (default `code/make_figures.py`,
override with `--entry`), hooks its `save()`, and measures every rendered
figure. The checks are real measurements of text bounding boxes and curve
vertices, not declaration strings. Use `--strict` in the final gate so any
error returns a non-zero exit code.

## 8. Boundary and attribution

- Templates provide **semantic topology and element grammar only**. Do not copy
  page geometry, margins, fonts, or float placement from any reference image;
  `references/source-learning.md` still governs that boundary.
- The layout catalogue, shape/color semantics, and connectivity checks here are
  inspired by the open-source `NewMathAgent` route-diagram workflow
  (skills/7Route-diagram) and reimplemented for this skill's matplotlib/LaTeX
  pipeline; no source code is copied.

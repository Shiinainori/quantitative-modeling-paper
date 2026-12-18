# Stage 4: Figures and Diagrams

## Goal

Create figures that carry evidence, not decoration. Every figure must answer a
question, expose a comparison, or explain a model or process.

Write the figure role as an argument in the manifest:

- what claim the figure supports;
- what comparison the reader should make;
- what mechanism the figure should reveal;
- what conclusion should not be inferred from it.

Read `references/competition-style.md` before choosing colors, icons, or chart
tools. Preserve an official template palette when one exists; otherwise use the
competition-safe fallback.

## Figure Manifest

List every final figure in `figures/FIGURES.json` with:

- stable id;
- output file;
- generating source;
- data keys;
- purpose;
- manuscript location;
- checks performed.

Use schema version 2. Each record must also declare:

- `argument_role`: `problem_framing`, `data_audit`, `model_mechanism`,
  `solution_convergence`, `main_result`, `validation`, `comparison`,
  `sensitivity`, `tradeoff`, `failure_case`, or `synthesis`;
- `chart_type`: the analytical form, such as line, scatter, interval, residual,
  calibration, Pareto, convergence, trajectory, network, geometry, or architecture;
- `supported_claim`: the proposition the visual is meant to establish;
- `manuscript_section`: the section label that introduces and interprets it;
- `comparison`: the baseline, scenario, model variant, criterion, or limit being
  compared; use an explicit non-applicability statement for pure schematics;
- `data_keys`: paths and JSON keys that generate the plotted values;
- `tool`: `matplotlib`, `r-ggplot2`, `tikz`, `svg`, `drawio`, or `other` with a
  documented reason.

Each record should also declare:

- `output_kind`: `vector`, or `raster` with an explicit justification;
- `palette_profile`: normally `competition-safe` or the official template name;
- `redundant_encoding`: the non-color channel used to distinguish series, such as
  line style, marker, hatch, direct label, or panel position;
- `icon_style`: normally `monochrome_line`;
- `series_colors`: the exact hex colors used for the plotted series when the
  figure has more than one series; the style gate rejects colors closer than
  CIELAB deltaE 12;
- `diagram_style`: for flow, architecture, framework, roadmap, or diagram
  figures, one of `mono`, `plain`, or `modern`, matching the global style;
- `diagram_layout` and `layout_rationale`: for every diagram/flow/roadmap figure,
  the topology family (`pipeline`, `routing-tree`, `swimlane`, `hub-spoke`,
  `loop`, `layered`, `hierarchy`, `matrix`) and a one-sentence reason it fits the
  figure's `argument_role`; see `references/route-diagram.md`;
- `visual_checks`: at least grayscale, contrast, final font size, clipping, and
  source-data consistency.

Figure scripts must read result artifacts or source data. Do not copy result
numbers into plotting code.

## Selection

Choose the visual form from the analytical task:

- distributions: histogram, density, ECDF, box/violin;
- relationships: scatter with fit/uncertainty, residual plots;
- comparison: dot plot, interval plot, paired plot, multi-panel comparison;
- time: line or trajectory with explicit time units;
- optimization: convergence, feasibility, Pareto front;
- prediction: observed-vs-predicted, residual diagnostics, calibration;
- process: flow, state, dependency, or architecture diagram;
- geometry: scaled schematic or annotated diagram.

Use multi-panel figures when the panels form one argument. Avoid unrelated
figures joined only to increase count.

For a multi-question modeling paper, consider one overall technical-route figure
near the problem analysis. It should expose the dependency chain and information
flow across data audit, assumptions, model construction, solution, settlement,
validation, and counterfactuals. A decorative icon strip is not a technical-route
figure because it does not carry state, constraint, or decision relationships.

## Quality Checks

Check:

- readable final print size;
- labels, units, legends, and panel identifiers;
- color accessibility and grayscale fallback;
- distinct hues for distinct series: no two series in the same or a near-identical
  color, and no palette color pair below CIELAB deltaE 12;
- no clipped text, overlapping labels, or unreadable ticks;
- vector output when the final format supports it;
- source-data consistency;
- body-text references and substantive interpretation;
- accessibility of uncertainty, not only point estimates.

Run:

```text
python <skill-root>/scripts/figure_style.py audit --root <workspace> --strict
```

To select a curated print preset:

```text
python <skill-root>/scripts/figure_style.py init --root <workspace> --preset elegant-print --diagram mono --force
python <skill-root>/scripts/figure_style.py mplstyle --root <workspace>
```

The style gate checks the declared palette, white background, contrast, vector
format, forbidden gradients or rainbow palettes, and manifest completeness. It
also checks argument role, analytical chart type, supported claim, comparison,
manuscript section, source-data keys, and rendering tool. It rejects palette and
per-figure series colors that are too close, and it rejects a diagram accent that
is too close to its tint. A print-style PASS does not establish that the figure
carries evidence.

Do not make a paper out of one repeated chart form. Once the paper has three or
more figures, use at least three distinct `chart_type` values and keep any single
type at or below 60% of the figures. A mechanism or flow figure, a convergence or
residual figure, a comparison figure, a sensitivity figure, and a result figure
are a sensible spread. `workflow_check.py` enforces the count.

No universal competition color palette or data-chart tool is prescribed. Check
the supplied current rules first. If they are silent, the bundled print-safe
styles are fallbacks chosen for grayscale legibility, contrast, and vector output.

For diagrams, preserve semantic topology. A pipeline must read as a pipeline;
an iterative process must show feedback; a hierarchy must show containment or
level. Do not force a fixed template when it misrepresents the logic.

Flowcharts use the diagram color configuration, not the data-series palette.
Keep one accent, one very light tint, and dark ink; do not assign near-identical
hues to different process roles, and do not use a rainbow or jet palette. Declare
`diagram_style` so the flow figure inherits the same accent and tint as the rest
of the paper.

The full layout catalogue, role-to-layout rules, print budgets, hard rules, and
the post-render self-check live in `references/route-diagram.md`. Reference
diagrams can be dropped into `figures/diagram_templates/` (or any folder named
in `STYLE.json`/`FIGURES.json` `diagram_templates`); the gallery is
configurable, not fixed. Measure geometry after rendering with
`python <skill-root>/scripts/diagram_kit.py geometry --root <workspace> --strict`.

Icons must come from one monochrome line family. Do not use emoji, glossy or 3D
icons, colored app icons, mixed stroke weights, or decorative icon rows.

## Visual Review

When a renderer is available, inspect the final rendered artifact. Record one of:

- `pass`;
- `issue` with file and concrete defect;
- `unavailable` with the missing dependency.

Use the image only after it is generated. Do not infer visual quality from source
code.

## Readiness Gate

The figure stage passes when every final figure:

- exists;
- is generated from recorded data;
- is referenced in the manuscript;
- has a purpose and caption claim;
- has no known clipping or source-data mismatch;
- passes deterministic checks or records unavailable checks honestly.

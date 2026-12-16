# Competition Visual and Writing Style

## Authority Order

Use the following order:

1. the user's recorded confirmation in `analysis/FORMAT_AUTHORITY.json` backed by
   the current official competition rules and required template;
2. user-provided school, journal, or organizer style guide;
3. this skill's conservative competition-safe fallback for evidence figures
   before final layout.

There is no single official RGB palette shared by all mathematical-modeling
competitions. Do not claim that a particular color set is mandated when the
competition only requires template compliance and print readability.

The fallback is not permission to write or compile a submission paper. If
`FORMAT_AUTHORITY.json` is blocked, final page geometry, fonts, TOC, page breaks,
anonymity, and figure/table layout remain unresolved. Benchmark papers belong to
a named competition and may inform expression and reasoning only; they are never
a layout authority.

## Paper Style

- Keep body text black or near-black on a white page.
- Preserve the supplied template's fonts, margins, heading hierarchy, line
  spacing, cover, and citation engine.
- Do not add a table of contents unless the current competition rules, user
  instruction, or template explicitly require one. Silence does not authorize a
  TOC.
- When the user-confirmed current template does not require chapter page breaks,
  use continuous body layout. Do not force each chapter onto a new page or use
  blank space to satisfy a body-page target.
- Benchmark-paper appearance is not a style requirement. Learn argumentative and
  linguistic moves, not cover pages, TOCs, page breaks, or decorative layout.
- Do not put headings on decorative colored blocks.
- Do not use gradients, page background colors, emoji, ornamental icons, or
  marketing-style callouts in the paper.
- Use bold as a restrained semantic index: decisive abstract results, key
  assumptions or constraints, main findings, failure conditions, and
  generalization boundaries may receive short anchors. Never bold whole
  sentences, paragraphs, headings, generic method labels, or every metric, and
  obey any template prohibition on emphasis.
- Use tables for exact values and figures for relationships or evidence.
- Keep Chinese punctuation, units, symbols, and numbering consistent.
- Do not turn every section into a bullet list. Use prose for reasoning and lists
  for procedures, assumptions, or parameter sets.

When no template specifies otherwise, Chinese body text may use a Song-style
serif and headings may use a Hei-style sans serif. Treat this as a fallback for
local evidence drafts only, not as a replacement for the official template and
not as permission to compile a submission paper while
`analysis/FORMAT_AUTHORITY.json` is blocked.

## Competition-Safe Palette

Use color as a secondary channel. Black, white, line style, marker shape, direct
labels, and panel layout must carry the meaning.

| Role | Hex | Use |
|---|---|---|
| ink | `#111827` | text, axes, outlines |
| blue | `#0072B2` | primary model or main result |
| teal | `#009E73` | secondary comparison |
| vermilion | `#D55E00` | emphasis, error, or proposed method |
| purple | `#6A3D9A` | third comparison series |
| gray | `#6B7280` | baseline, reference, de-emphasis |
| background | `#FFFFFF` | page and figure background |

Rules:

- Do not use more than five data colors in one panel. Prefer small multiples,
  direct labels, or grouping.
- Do not encode categories by color alone. Add line style, marker, hatch, direct
  label, or panel position.
- Avoid saturated neon colors, rainbow/jet colormaps, red-green-only contrasts,
  heavy fills, gradients, 3D effects, shadows, and dark backgrounds.
- Keep one meaning per color across the paper.
- A grayscale render must still preserve the main comparison.

## Curated Print Presets

The legacy source drawing system contains a larger curated palette pool and uses
a stable choice within one paper. This skill adopts that principle, not the
entire random pool. These presets are adjusted to keep semantic ink above 3:1
contrast on white:

| Preset | Semantic colors | Use |
|---|---|---|
| `competition-safe` | `#111827 #0072B2 #009E73 #D55E00 #6A3D9A #6B7280` | default, strongest print contrast |
| `elegant-print` | `#4A86A6 #C76A2C #4A9F7E #75629F #A75A69 #6B7280` | elegant look with printable ink |
| `okabe-ito-print` | `#0072B2 #D55E00 #009E73 #CC79A7 #5B5B5B #111827` | color-vision accessibility |
| `tol-muted-print` | `#4477AA #B24F64 #228833 #7B5D00 #4F7F8F #111827` | muted multi-series comparison |
| `journal-print` | `#3F7F9F #B86653 #4A9478 #6B7280 #75629F #111827` | restrained journal style |
| `morandi-print` | `#53646E #8C6B64 #68765A #7B5E55 #6A5F67 #111827` | low-saturation qualitative figures |

Choose one preset for the whole paper unless the official template specifies
otherwise. Do not rotate palettes figure by figure merely to create variety.

Diagram style variants inspired by the same system:

- `mono`: white background, black/gray line work; safest for anonymous print.
- `plain`: warm brown accent `#A37043` with a very light tint only when color is
  allowed and the template already supports accents.
- `modern`: indigo accent `#435CA3` with a very light tint, subject to the same
  white-background and contrast checks.

Only one diagram family may be used in a paper. The user's explicit template or
color choice overrides these fallbacks.

Set the family at project initialization:

```text
python <skill-root>/scripts/figure_style.py init --root <workspace> --preset elegant-print --diagram mono --force
```

## Icons and Diagram Marks

- Use one icon family throughout.
- Prefer monochrome line icons using `ink` or `gray`.
- Use a single stroke weight, normally about 1.0-1.5 pt at final print size.
- Do not use emoji, glossy app icons, 3D icons, shadows, gradients, mixed filled
  and outline styles, or decorative icon rows.
- Icons are labels, not evidence. Pair them with text when their meaning could be
  ambiguous.
- In diagrams, arrows, borders, fills, and icon colors must not add a second
  unrelated semantic system.

## Chart Tool Policy

- Data charts: matplotlib is the default because it gives stable vector output,
  font control, and reproducible dimensions.
- Final data figure formats: PDF or SVG. PNG is acceptable only for raster data
  or when the submission requires it; use at least 300 dpi and mark the exception.
- Tables: use the template's LaTeX table package, preferably `booktabs`.
- Precise diagrams: prefer TikZ or SVG so text and lines remain vector.
- Draw.io may produce SVG/PDF only after checking fonts, clipping, and export size.
- HTML-rendered figures are acceptable only when the user explicitly needs that
  pipeline and the final PDF/SVG has been visually inspected.
- Plotly may be used for interactive exploration, but not as a default final
  competition figure exporter.
- Do not submit screenshots of charts, notebooks, spreadsheets, or browser windows.

The generated matplotlib style follows the legacy publication defaults: white
background, left/bottom axes, outward ticks, no legend frame, embedded TrueType
fonts, 300 dpi raster fallback, and one fixed categorical cycle per paper.

## Required Checks

Before a figure enters the paper:

- background is white or near-white;
- every text color has at least 4.5:1 contrast against its background;
- every non-text graphical mark has at least 3:1 contrast;
- multi-series figures remain distinguishable without color;
- icons use the declared monochrome family and stroke weight;
- final output is vector unless a documented raster exception exists;
- no gradients, rainbow/jet palettes, shadows, 3D perspective, or clipping;
- text remains readable at its final inserted size.

Use `figure_style.py` for deterministic checks. The final rendered figure still
requires visual inspection because source checks cannot detect every overlap or
font substitution.

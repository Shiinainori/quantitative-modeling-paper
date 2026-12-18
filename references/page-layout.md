# Page-Level Layout Audit

Source checks cannot see a half-empty page. A `[htbp]` float that lands at the
page foot, or a float pushed to the next page, leaves a fully white strip whose
only symptom is missing ink. `scripts/page_layout_check.py` measures the rendered
PDF page by page and turns that symptom into a blocking finding.

## Command

```text
python <skill-root>/scripts/page_layout_check.py --root <workspace> --strict
python <skill-root>/scripts/page_layout_check.py --root <workspace> --body-start 2 --body-end 28
```

The default input is `<workspace>/paper/main.pdf`; the report is written to
`audit/PAGE_LAYOUT.json`. Run it after every recompilation; the compile stage of
`workflow_check.py` runs it automatically when a PDF is present.

## Measured signals

- `density`: fraction of page pixels darker than 200/255. Ink on a text page is
  typically 0.05-0.09; a code listing is 0.03-0.05.
- `bottom_gap`: distance from the last wide content row to the page foot.
- `internal_band`: longest run of near-white rows strictly inside the content
  span, as a page fraction. Inter-line spacing is under 1%; a float void is 12%
  or more.
- `ratio`: page density divided by the median density of the body pages.

Page numbers and running feet are ignored when locating the content span: a row
counts as content only when its ink covers at least 2% of the page width, so a
centred page number cannot mask a bottom gap.

## Body range

The median is computed over body pages only. Front matter and the code appendix
are sparser than prose and would drag the median down, so the default range ends
at the page that opens with an appendix heading (`附录` or `Appendix`). When a
workspace uses a different structure, pass `--body-start` / `--body-end`.

## Verdicts

Blocking (problem):

- `near-blank page`: density below 0.012 inside the body.
- `half-empty page`: density below 45% of the body median.
- `bottom void`: bottom whitespace of 30% or more while density is below 70% of
  the median.
- `float void`: an internal white band of 12% or more of the page height while
  density is below 80% of the median.

Warning, and blocking under `--strict`:

- density between 45% and 55% of the median;
- an internal band of 12% or more with otherwise normal density;
- bottom whitespace of 30% or more with otherwise normal density.

The last body page is exempt from the two bottom-whitespace rules: a short final
page followed by an appendix that starts on a fresh page is correct typesetting.
Density and internal-band checks still apply there.

Calibration on real submissions: a 52-page 0.7.3 PDF flagged pages 5, 9, and 16
(model-assumption page ending early, and two pages where floats left a table or
figure stranded); a 60-page 0.7.2 PDF flagged page 23 (figure followed by a third
of a page of white). Normal text pages and code listings were not flagged.

## Repair

Never stretch spacing or insert `\vspace` to fill a void. Either move the float
nearer its first reference (`[!htbp]`, or place it before the paragraph that
cites it), let the text flow, or cut prose. A page that is legitimately short
because a section ends gets a `--body-end` boundary, not padding. Report any
remaining flag in `paper/COMPILE_REPORT.md` with the page number and cause.

## Limits

The audit is geometric, not semantic. It cannot tell an intentional figure-only
page from a stranded float, so read the flagged page before "fixing" it. It also
does not replace the figure-level checks in `references/route-diagram.md`; a page
can pass density and still contain overlapping labels.

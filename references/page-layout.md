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
- `half-empty page`: density below 39% of the body median **and** a structural
  hole (an internal white band of 10% or more, or a bottom gap of 16% or more).
  A figure-only page can be legitimately sparse, so low ink alone is not a
  defect; the gate requires a visible hole. The 39% line catches a table-only
  float page at about 36% ink while an acceptable distributed figure page at
  about 40% ink stays clean.
- `bottom void`: bottom whitespace of 30% or more while density is below 70% of
  the median.
- `float void`: an internal white band of 10% or more of the page height while
  density is below 80% of the median.

Warning, and blocking under `--strict`:

- an internal band of 10% or more with otherwise normal density;
- bottom whitespace of 30% or more with otherwise normal density.

The last body page is exempt from the two bottom-whitespace rules: a short final
page followed by an appendix that starts on a fresh page is correct typesetting.
Density and internal-band checks still apply there.

Calibration on real submissions: the 56-page 0.7.4-2 PDF had table-only float
pages 9 and 14 at 36%/31% of median ink with 17-19% bottom gaps; with these
thresholds both are flagged. After the tables were compacted and placed inline,
the 55-page PDF's sparsest page is a distributed figure page at 40.1% ink and
passes. A 52-page 0.7.3 PDF flagged pages 5, 9, and 16; a 60-page 0.7.2 PDF
flagged page 23. Normal text pages and code listings were not flagged.

## Typography gate

`scripts/paper_typography_check.py` reads per-character font sizes from the
compiled PDF and blocks two defects that text checks cannot see:

```text
python <skill-root>/scripts/paper_typography_check.py --root <workspace> --strict
```

- **missing title**: the abstract page (default page 1) must contain a text run
  at least 1.20x the body font size, with at least four characters, above the
  abstract heading (`摘要` / `Abstract`);
- **abstract body size differs from the body**: the dominant abstract font size
  must be within +/-8% of the dominant body font size. An abstract set in 10.5pt
  while the body is 12pt fails.

The report is written to `audit/TYPOGRAPHY.json`. Defaults: abstract page 1,
body pages 2 through the page before the appendix. Override with
`--abstract-page`, `--body-start`, `--body-end`, `--title-ratio`, or
`--abstract-tolerance`. Without `pypdfium2` the audit reports `unavailable`
rather than inventing a verdict.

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

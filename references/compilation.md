# Stage 6: Compilation and Submission Checks

## Goal

Compile the current source with the template's actual engine and verify the final
file, not an older PDF or a source-only approximation.

## Format Authority Gate

Do not compile a submission PDF until `analysis/FORMAT_AUTHORITY.json` is
`confirmed` by the user. Valid confirmation requires a non-empty user answer or
a non-empty current template or organizer-rule file; `confirmed_by` must be
`user`. Missing confirmation blocks compilation and final-layout review even if
the source tree already contains a PDF.

## Environment Detection

Detect and record:

- Python interpreter and version;
- `xelatex` or the template's required engine;
- `bibtex` or `bibtexu`;
- required fonts, class files, packages, and external programs.

If a package is missing, report the exact missing dependency. Do not silently
switch template, engine, font, or citation style.

## Compilation Sequence

For a standard BibTeX workflow:

```text
xelatex -interaction=nonstopmode main.tex
bibtex main
xelatex -interaction=nonstopmode main.tex
xelatex -interaction=nonstopmode main.tex
```

Use the number of passes required by the actual TOC, cross-references, and
bibliography. Do not use `latexmk` unless the user's template explicitly requires
it.

## Error Handling

Read the first real error in the log and fix that location. Common classes:

- unmatched math delimiters;
- undefined control sequence;
- missing package;
- broken bibliography syntax;
- malformed table or float placement;
- missing figure file;
- font/glyph failure.

Do not use a broad regular expression to rewrite mathematics. Do not change the
template preamble or class to hide an error. Recompile after each focused batch.

## Final Artifact Checks

Check:

- PDF exists and begins with `%PDF-`;
- PDF is newer than active source files;
- no undefined references or citations;
- bibliography keys and numbering match the manuscript;
- all figures used by the output exist and render correctly;
- abstract matches the competition page rule;
- anonymous information is absent when required;
- page limit, TOC, appendices, and code listing follow the supplied rules;
- no table of contents is present unless the supplied rules require one;
- body sections use continuous layout unless the template requires chapter page
  breaks;
- no forced page breaks, enlarged spacing, oversized floats, or blank regions
  are used merely to reach a body-page target;
- the PDF has no unexplained half-empty pages, orphaned headings, or large
  bottom whitespace caused by manual page breaks;
- `page_layout_check.py --strict` reports no half-empty page, bottom void, or
  internal float void; see `references/page-layout.md` for the measured signals,
  the body-range rule, and the repair constraint (move the float or cut prose,
  never pad with spacing);
- the abstract page carries a title above the abstract heading and the abstract
  font size matches the body; `paper_typography_check.py --strict` reports no
  missing title and no abstract/body size mismatch (`audit/TYPOGRAPHY.json`);
- no known clipping, missing glyphs, or unreadable figures;
- `literature_gate.py` strict audit passes;
- `plagiarism_check.py` local-only audit passes against the final PDF with the
  user's explicit threshold.

## Compile Report

Write `paper/COMPILE_REPORT.md` with:

- source tree and template;
- commands and tool versions;
- pass/fail status;
- page count and output hash;
- warnings and unavailable checks;
- literature audit path;
- similarity audit path, user threshold, and local-only status;
- unresolved submission tasks that require a human.

The PDF hash and page count must come from the same final file. If the PDF changes,
regenerate the report.

## Readiness Gate

The submission is not complete when:

- the format authority is incomplete, not confirmed by the user, or backed only
  by an AI-written status flag;
- the PDF is missing or stale;
- a citation is unverified;
- a required figure is missing;
- the document still contains placeholders;
- the page-layout audit is missing, stale, or reports a blocking page;
- the literature audit is unavailable or failed;
- the local similarity audit is unavailable, failed, not bound to the final PDF,
  or uses a threshold that was not explicitly supplied by the user;
- any external plagiarism service was called or proposed as a substitute for the
  required local-only gate;
- a required competition rule was not checked.

In an integrated workspace, the compilation stage also requires a fresh
`audit/verdicts/format.json` from the layout-only pass and a fresh
`audit/verdicts/verify.json` bound to the final source, PDF, and compile report.
Formatting may not change results, formulas, citation meanings, or conclusions.
The final delivery verdict is checked after local similarity screening.

# Stage 6: Compilation and Submission Checks

## Goal

Compile the current source with the template's actual engine and verify the final
file, not an older PDF or a source-only approximation.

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
- no known clipping, missing glyphs, or unreadable figures;
- `literature_gate.py` strict audit passes.

## Compile Report

Write `paper/COMPILE_REPORT.md` with:

- source tree and template;
- commands and tool versions;
- pass/fail status;
- page count and output hash;
- warnings and unavailable checks;
- literature audit path;
- unresolved submission tasks that require a human.

The PDF hash and page count must come from the same final file. If the PDF changes,
regenerate the report.

## Readiness Gate

The submission is not complete when:

- the PDF is missing or stale;
- a citation is unverified;
- a required figure is missing;
- the document still contains placeholders;
- the literature audit is unavailable or failed;
- a required competition rule was not checked.

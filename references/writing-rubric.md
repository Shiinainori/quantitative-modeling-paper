# Writing Quality Rubric

This rubric guides revision. `paper_quality_audit.py` gives a diagnostic score,
but the final judgment requires reading the paper.

## Dimensions

| Dimension | What good looks like |
|---|---|
| Structure | Sections serve an argument; no ornamental sections |
| Abstract | Each question has method, decisive result, mechanism/comparison, boundary; permitted emphasis highlights 1--3 key values or a key formula |
| Emphasis | Short permitted bold anchors index the decisive assumption consequence, model term, result, validation condition, and generalization boundary without turning prose into a bold wall |
| Assumptions | Key simplifications state evidence, model effect, and bias/regime |
| Argument | Model choices have reasons, alternatives, and failure conditions |
| Results | Numbers are interpreted and connected to mechanism and consequence |
| Depth | The body has enough substantive reasoning, not only headings and tables |
| Evidence | Validation, conservation, sensitivity, and uncertainty are integrated |
| Literature | Verified sources support methods and comparisons, not decorative count |
| Language | No workflow jargon, AI filler, bullets, or repeated paragraph openings |
| Rhetoric | Thesis and synthesis distinguish the paper from a staged solution log |
| Generalization | Transferable model structure, adjacent uses, and re-identification boundary are explicit |
| Appendix | Reader-facing reproducibility record: environment, dependencies, problem-organized code/data/outputs; no audit or workflow trail |

## Bands

- **Strong, 78-100**: argument is coherent and result interpretation is
  consistently deeper than reporting.
- **Developing, 68-77**: evidence is present, but several questions remain
  descriptive or lack comparison/sensitivity.
- **Needs revision, below 68**: the manuscript is mainly an artifact report,
  result narration, or template expansion.

The score is not a competition grade. A high score cannot rescue unsupported
numbers; a low score cannot be fixed by adding filler words.

## Mandatory Revision Triggers

Revise before submission if any of these holds:

- no abstract, results section, or limitations section;
- a question has no result interpretation beyond a table;
- the main model choice has no rationale;
- no comparison/alternative exists for a central claim;
- sensitivity is absent for a parameter that could change the conclusion;
- internal workflow language appears in the paper;
- an appendix registers audit/build/checker files or contains instructions aimed
  at a future author rather than the reader;
- several paragraph openings reuse a formulaic "not A, but B" contrast;
- a multi-question paper claims a reusable model but gives no transferable
  structure or re-identification boundary;
- a key assumption has no basis or model consequence and reads like a process declaration;
- the abstract only sequences methods and outputs without a cross-question synthesis;
- permitted emphasis is absent from the abstract or from every substantive
  argument role that carries a decisive body claim;
- emphasis marks whole sentences, paragraphs, headings, generic method names, or
  so many metrics that it stops functioning as a hierarchy;
- length increases through run narration rather than modeling judgment;
- a reference cannot be verified;
- a claim reports a capability marked fail or pending;
- a result number cannot be traced to an artifact.

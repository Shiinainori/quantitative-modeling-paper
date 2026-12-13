# Visual-Assisted Corpus Reading

Use model vision only after structural extraction has identified which pages are
worth looking at. The purpose is to understand charts, diagrams, equations, and
table organization that OCR cannot interpret reliably.

## Extraction Order

1. Try the PDF text layer first. Do not OCR pages that already expose usable
   headings, captions, and body text.
2. For scans, run OCR with a page-hash cache. Reuse unchanged page output and
   retry only failed or incomplete blocks.
3. Profile the OCR/native text with `paper_structure.py profile` to locate body,
   references, appendix, figure captions, table captions, and argument-role pages.
4. Build a bounded visual pack:

   ```text
   python <skill-root>/scripts/visual_review_pack.py \
     --paper <paper.pdf> \
     --profile <profile.json> \
     --out-dir <local-visual-review> \
     --max-pages 8 \
     --width 1400
   ```

5. Inspect the selected local images with the model's visual capability. If the
   platform supports cropping, inspect the figure or table region rather than
   the whole page. Work in small batches and write notes immediately.

## Context Discipline

- Keep source images local. Do not paste them into a long conversation block.
- Review at most a small evidence-focused page pack at a time, normally 4-8
  pages, and reset to structured notes before opening the next batch.
- Write only chart type, caption, axes, units, legend semantics, comparison,
  uncertainty, visible limitation, page/panel locator, and confidence.
- Do not transcribe an entire page and do not retain the image in later prompts.
- Never infer a small numeric table cell from vision alone. Cross-check it with
  OCR/native text or mark it unresolved.

## What Vision Should Recover

- chart type and the comparison encoded by color, line, marker, or panel;
- axis labels, units, scales, uncertainty bands, and legend meaning;
- diagram topology, flow direction, feedback, and hierarchy;
- formula or equation structure when OCR produces unusable symbols;
- table row/column organization and which cells carry the decisive result.

## Output Contract

Store `VISUAL_NOTES.jsonl` or `VISUAL_NOTES.md` beside the local visual pack.
Each record should contain:

- source paper id and page/panel locator;
- visual id or caption identifier;
- chart/diagram/table type;
- thesis the visual is used to support;
- observable comparison and evidence;
- OCR/vision conflicts and resolution status;
- whether exact numbers still require source-level verification.

Vision notes are observations, not paper prose. Use them to plan new evidence
and visual forms, never to copy a source paper's visual arrangement.

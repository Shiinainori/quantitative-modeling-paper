# Version History

## 0.7.1: User-Confirmed Format Authority, Rule-Governed Layout, and Isolated Corpus Learning

- Adds `analysis/FORMAT_AUTHORITY.json`, which starts as `blocked` and may be
  confirmed only by the user with a non-empty format answer or a non-empty
  current template/organizer-rule file. A bare status flag or assistant-written
  confirmation is invalid.
- Blocks manuscript writing, final figure/table layout, PDF compilation, and
  layout-compliance claims until the authority is confirmed by the user. Problem
  analysis, modeling, implementation, evidence computation, literature
  verification, and corpus learning remain allowed.
- Requires `corpus_curator.py` to record a competition and keeps learned writing
  observations isolated by competition. Every paper record declares
  `learning_scope`, `layout_use: forbidden`, and the current-template rule as the
  only layout authority.
- Separates benchmark writing logic from benchmark page furniture.
- Omits a table of contents unless the current rules, user instruction, or
  template explicitly require it.
- Requires continuous body layout by default and forbids using forced page
  breaks, enlarged spacing, or blank space to manufacture a page count.
- Adds writing-stage checks for rule-driven TOC use and excessive body page
  breaks. The checks fail before compilation when these layout rules are absent.
- Counts forced breaks only inside the manuscript body, so required separators
  for the abstract page, references, and appendix are not misreported as page
  padding.
- Allows a versioned repository checkout label and the installed skill name to
  differ only by their version suffix, so the same source tree validates both
  in its continuity repository and in a correctly named skill directory.
- Keeps the 0.7.0 modeling, literature, similarity, figure, PDF, and runtime
  identity capabilities unchanged.

## 0.7.0: Independent Runtime Identity

This release starts a separately named skill line and preserves the complete
0.6.5 modeling, writing, literature, similarity, figure, PDF, and workflow
capabilities.

- All generated workspace markers and figure headers use
  `quantitative-modeling-paper-v0-7`.
- Crawling and literature verification share a neutral default HTTP identity
  configurable through `QUANTITATIVE_MODELING_PAPER_USER_AGENT`.
- `robots.txt` checks and page requests use the same resolved identity.
- Portable self-check reports record `.` and the skill directory name instead of
  an absolute host path or username.
- Legacy-vendor audit needles are encoded to remove literal ecosystem names
  without reducing self-check or paper-process detection coverage.
- The skill keeps its own assets, references, scripts, tests, and templates; it
  has no dependency on another installed skill directory.

## 0.6.5

Current predecessor: research-narrative prose, clean reproducible appendices,
cap-aware structure maturity, technical-route visuals, readable abstracts,
whole-paper evidence emphasis, formulaic-prose detection, model generalization,
semantic visual evidence, verified literature, and local-only similarity audit.

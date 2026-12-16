# Paper Rhetoric: Scientific Writing Versus a Run Log

Use this reference when a draft is technically correct but still reads like an
AI solution trace, an artifact report, or a checklist. The target is not more
formal language and not more paragraphs. The target is a visible scientific
argument: why a simplification is allowed, what a result changes, and where the
claim stops.

## 0. Research Narrative, Not Workflow Narration

The default explanatory chain for a substantive passage is:

```text
problem or bottleneck -> observable criterion -> model decision -> evidence ->
interpretation -> consequence -> boundary
```

The prose should make modeling decisions, mechanisms, comparisons, and limits
visible. It should not narrate the author's sequence of tool use, file creation,
checking, repair, or future maintenance. Tool and file names are not scientific
objects unless the supplied competition explicitly requires a reproducibility
record outside the paper.

Prefer direct propositions:

```text
Weak: 现在需要先完成数据核验，再进入模型构建阶段。
Better: 订单记录缺失率低于 0.3%，因此删除缺失订单不会改变日销量排序。

Weak: 若后续正文需要引用该方法，应先核验来源。
Better: 该方法的选择依据来自已核验的记录及其适用条件。
```

The stronger versions answer a scientific question. The weaker versions tell a
future author what to do.

## 1. The Paper-Level Proposition

Before the abstract, write one sentence that connects the whole paper:

```text
The endpoint cannot be inferred from [naive observable] because [mechanism].
Keeping [modeling object] changes [criterion/decision], and the decisive
comparison is [baseline/counterfactual].
```

This proposition must be problem-specific. A sentence that would fit any
modeling paper, such as "a model is established to solve the problem", is not a
thesis.

## 2. Abstract: Thesis, Progression, Synthesis

A defensible abstract has three jobs:

1. name the technical tension and central proposition;
2. show how the questions add mechanism, criterion, or decision rather than
   merely executing steps;
3. synthesize what remains true across the questions and where it stops.

Question-by-question paragraphs are acceptable. Their presence is not evidence
of AI style. The failure mode is a sequence such as "first use method A, then
use method B, finally obtain number C" with no explanation of why the model or
decision changed.

For each question paragraph, try to include:

- the new bottleneck or constraint;
- the resulting equation, criterion, or algorithmic increment;
- a decisive number or comparison;
- the mechanism that makes the number meaningful;
- a consequence for the next question or engineering decision.

Unless the competition rules or supplied template prohibit emphasis, use bold
for 1--3 decisive numbers in each abstract paragraph or for a key equation term
that carries the central mechanism. The abstract is the first layer of a
whole-paper emphasis hierarchy, not the only place where emphasis is allowed.
Do not bold whole sentences, generic method names, or every metric. The reader
should see the headline result before the supporting explanation, while an
unemphasized reading must remain complete and grammatical.

Do not force every paper into the same paragraph order. Do require a
cross-question synthesis unless the competition rules or a very short paper make
that structurally impossible.

## 3. Whole-Paper Emphasis Hierarchy

Emphasis is a reading index for decisions and evidence, not decoration. When the
supplied rules and template permit it, distribute short bold anchors across the
argument roles that actually exist in the paper:

- a key assumption's consequence or valid regime;
- a decisive equation term, constraint, state relation, or information boundary;
- the model's decisive result or baseline comparison;
- a validation result, failure condition, or counterfactual conclusion;
- a limitation, transferable structure, or generalization boundary.

Use `\textbf{...}` for prose and `\mathbf`/`\bm` only for a genuinely decisive
mathematical term. One to three short anchors per substantive section are
normally enough. The exact count follows the paper's argument, not a quota. Do
not bold every paragraph, every number, whole sentences, headings, generic
method names, or artifact and workflow labels. A reader can omit the emphasis
and still encounter complete, grammatical prose.

If the current rule or template prohibits emphasis, record the prohibition and
use another hierarchy such as sectioning, equation display, or table structure.
Do not imitate the visual density of a benchmark paper without checking what
that density is emphasizing.

## 4. Assumptions: Simplification With Consequences

An assumption section is part of the model argument, not an audit log. A key
assumption normally answers four questions:

1. What does the problem, data, or scale evidence allow us to simplify?
2. Which term, degree of freedom, boundary, or parameter is removed?
3. How does that change the equation, criterion, or interpretation?
4. What is the likely bias direction or valid regime?

A short list can be appropriate when every item is genuinely simple. A long list
is not automatically stronger. The critical distinction is whether the reader
can see why the simplification is defensible.

Avoid workflow language such as:

- "the following verifiable and traceable assumptions";
- "the model is auditable" or "the assumptions pass the quality gate";
- "the processing pipeline closes the loop";
- "the result file proves the assumption".

Replace it with scientific language:

- "the prescribed radius is the only shrinkage observation, so the radius history
  is treated as an exogenous input";
- "the length-to-radius ratio and end-area share support a radial mid-section
  approximation";
- "the missing latent-heat and activity parameters are not identifiable from the
  supplied data, so the baseline omits them and their omission will bias the
  surface energy balance by an unresolved direction".

If a simplification determines the computational domain, give it a dedicated
justification paragraph or subsection even when the remaining assumptions are
listed briefly.

## 5. Equations Need a Reason Before They Appear

Weak:

```text
The temperature satisfies the heat equation.
```

Stronger:

```text
The end-area share is small and the radial diffusion time is comparable to the
reported window, while no axial data are supplied. The solution therefore keeps
the radial field and treats the mid-section as one-dimensional; an axial model
would add a boundary distribution that the data cannot identify.
```

The second version makes the domain choice falsifiable: new axial boundary data,
a short length-to-radius ratio, or a different observation window could overturn
it.

## 6. A Result Must Do More Than Appear

Use the following diagnostic chain for a major result:

```text
observation -> comparison -> mechanism -> consequence -> boundary
```

The comparison may be a baseline model, an alternative criterion, a previous
question, a mesh refinement, a counterfactual, or a sensitivity scenario. The
mechanism should point to an equation, boundary, scale, or dependency. The
consequence should affect the next decision or interpretation.

Numbers are not automatically evidence of depth. Many precise numbers with no
comparison can still be a run log.

## 7. Counterfactuals and Competing Effects

When two changes occur together, a net difference does not identify either
cause. Prefer a small factorial design:

```text
baseline
change A only
change B only
change A and B
```

Report main effects and interaction separately when the executable artifacts
support it. If the controlled runs do not exist, state that causal attribution
is unresolved.

## 8. Anti-AI-Style Diagnostics

Revise when several of these appear together:

- the abstract opens with a generic declaration instead of a technical tension;
- every question follows the same "first, then, finally" syntax;
- assumptions are only short assertions and have no evidence or consequence;
- model choices are justified mainly by convenience or software availability;
- figures are introduced by "the figure shows" but not used to test a claim;
- limitations are generic future-work statements unrelated to the results;
- the paper grows by adding procedural detail rather than modeling judgments;
- exact numbers appear without comparison, units, or scientific meaning.

Do not automatically ban rhetorical labels such as "Problem 1" or "first".
Judge the reasoning behind the label.

## 9. Opening Diversity and Template Contrast

Repeated paragraph openings such as "不是 A，而是 B" or "并非 A，而是 B" create a
recognizable generated-paper cadence even when each individual contrast is true.
Use the construction only when the rejected alternative and the adopted mechanism
are both essential. Otherwise write the technical proposition directly:

```text
Weak cadence: 不是追求更复杂预测，而是信息集决定模型边界。
Direct form:   模型边界由0:00可获得的信息集决定；当日真实值只能在结算阶段进入。
```

Audit the abstract and section openings together. A pattern in one paragraph can
be scientific emphasis; the same skeleton at several openings is a style defect.

## 10. Model Generalization

For a reusable modeling paper, add a substantive generalization boundary rather
than a generic future-work paragraph. State:

- the transferable state transition, constraints, information set, and settlement
  rule;
- adjacent systems to which the structure applies;
- the evidence or assumptions that remain valid;
- new parameters, couplings, safety constraints, or data requirements that must
  be rebuilt before reuse;
- why the current numerical result must not be transferred unchanged.

## 11. Final Section Review

- Does the opening name a concrete failure of a naive answer or decision?
- Can the central proposition be stated before the model equations?
- Does each question change the mechanism, criterion, constraint, or decision?
- Does every key assumption have a reason and consequence?
- Is there an alternative, baseline, or counterfactual for central claims?
- Is sensitivity tied to a parameter that can reverse a conclusion?
- Does the limitation state a valid regime or direction of bias?
- Does the paper state what modeling structure generalizes and what must be
  re-identified for a new object?
- Does permitted emphasis form a whole-paper hierarchy: decisive abstract values
  plus short anchors at the key assumption, model, result, validation, and
  generalization roles that actually occur?
- Is every emphasis unit a short, interpretable claim support rather than a whole
  sentence, paragraph, heading, method label, or generic workflow term?
- Can a reader identify which new evidence would falsify the main claim?

## 12. Appendix: Reproducibility, Not an Audit Trail

An appendix is part of the paper, so the same reader-facing standard applies.
Its purpose is to let another person inspect or reproduce the computation, not
to expose how the manuscript was assembled.

A clean code/data appendix normally has:

- one short lead paragraph naming the language, core dependencies, and what the
  appendix contains;
- subsections organized by question, model component, or mathematical function;
- complete runnable entry points or genuinely useful core snippets with concise
  comments where the logic is non-obvious;
- input/output descriptions, parameter choices, and any supplemental tables or
  results that the body genuinely needs.

Do not include:

- `audit/`, compile logs, similarity reports, workflow receipts, quality-gate
  reports, or internal checker files;
- instructions to later authors such as `if the main text later needs ...`,
  `do not cite from memory`, or `the result file proves ...`;
- AI prompts, chat transcripts, self-reviews, plan files, or statements about how
  the document was generated or checked;
- generic software instructions that do not identify a model, data object,
  parameter, or output.

The competition may require source code or particular appendix formatting. Follow
that rule, but do not infer that internal workflow artifacts also belong in the
submission.

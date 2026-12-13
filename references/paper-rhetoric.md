# Paper Rhetoric: Scientific Writing Versus a Run Log

Use this reference when a draft is technically correct but still reads like an
AI solution trace, an artifact report, or a checklist. The target is not more
formal language and not more paragraphs. The target is a visible scientific
argument: why a simplification is allowed, what a result changes, and where the
claim stops.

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

Do not force every paper into the same paragraph order. Do require a
cross-question synthesis unless the competition rules or a very short paper make
that structurally impossible.

## 3. Assumptions: Simplification With Consequences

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

## 4. Equations Need a Reason Before They Appear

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

## 5. A Result Must Do More Than Appear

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

## 6. Counterfactuals and Competing Effects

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

## 7. Anti-AI-Style Diagnostics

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

## 8. Final Section Review

- Does the opening name a concrete failure of a naive answer or decision?
- Can the central proposition be stated before the model equations?
- Does each question change the mechanism, criterion, constraint, or decision?
- Does every key assumption have a reason and consequence?
- Is there an alternative, baseline, or counterfactual for central claims?
- Is sensitivity tied to a parameter that can reverse a conclusion?
- Does the limitation state a valid regime or direction of bias?
- Can a reader identify which new evidence would falsify the main claim?

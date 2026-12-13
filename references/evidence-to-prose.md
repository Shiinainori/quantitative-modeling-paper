# Evidence-to-Prose Depth

Use this reference when a manuscript has correct numbers but still reads like an
artifact report. The goal is not more words. The goal is to expose why a model
choice was needed, what a result means, and where the claim stops.

## Diagnose the Weak Draft

A weak modeling paper often has these symptoms:

- the first paragraph restates the task instead of naming the technical conflict;
- equations arrive before the model reduction is justified;
- each question repeats the same workflow with a new parameter;
- result sections say “the figure shows” and then list values;
- no meaningful baseline, alternate criterion, or counterfactual exists;
- sensitivity appears only as a decorative table;
- limitations are generic and do not state a bias direction;
- references are attached to broad background but do not support the exact claim.

Do not fix these symptoms by adding adjectives. Add a missing decision, criterion,
comparison, or boundary that is already supported by artifacts.

## Six Transferable Moves

### 1. Scale Gate Before the Model

Before presenting a governing equation, test whether the intended reduction is
defensible. Examples of legitimate gates are:

- length-to-radius ratio and end-area share for a one-dimensional approximation;
- diffusion time versus observation window;
- heat/mass Biot numbers for internal versus surface resistance;
- collision-region bounds before a search;
- expected monotonicity or unimodality before an optimizer;
- prediction horizon versus stationarity assumptions.

The paragraph must do real work: name the candidate simplification, compute a
quantity or condition, and state what would invalidate it. “For simplicity” is
not a scale gate.

### 2. Question Increment Chain

For every question after the first, state:

```text
What new mechanism, criterion, constraint, or decision appears?
Which equation, boundary, variable, or algorithm must change because of it?
What observable difference should that change create?
What would falsify the expected difference?
```

If two questions only change a parameter value and no interpretation changes,
consider combining their discussion unless the competition explicitly requires
separate answers.

### 3. Criterion as the Center

Turn vague requirements into observable criteria. “Dry” becomes a threshold on
the field maximum; “safe” becomes a distance or constraint margin; “good fit”
becomes a named error and tolerance. Then compare the chosen criterion with a
credible surrogate. A surface or mean criterion that would stop early is a strong
comparison when the task requires every location to pass.

Always report both the decision and its consequence:

```text
criterion -> time/state at which it passes -> what remains unsatisfied -> why that matters
```

### 4. Five-Beat Result Paragraph

Use one or more paragraphs per major result:

1. Observation: quantity, location, time, unit, and comparison target.
2. Comparison: baseline, alternate criterion, counterfactual, or previous model.
3. Mechanism: the equation, boundary, scale, or dependency that explains it.
4. Consequence: what changes for the next question or engineering decision.
5. Boundary: condition under which the explanation may fail.

Do not force all five beats into one sentence. Short papers can compress them,
but the comparison and mechanism must remain visible.

### 5. Counterfactual Decomposition

When two changes occur together, a net difference is not a causal explanation.
Build a small factorial comparison if the executable artifacts permit it:

```text
baseline
change A only
change B only
change A + B
```

Report the two main effects and the interaction. If a controlled scenario cannot
be run, explicitly say the attribution remains unresolved. Never assign the whole
net difference to the most visually obvious change.

### 6. Assumption Rationale

Convert workflow declarations into scientific simplifications. A useful key
assumption states:

```text
evidence -> omitted term/degree of freedom -> model consequence -> bias/regime
```

Do not require every simple assumption to become a full paragraph. Require a
separate justification when the assumption changes the computational domain,
makes an unidentifiable parameter disappear, or controls the main conclusion.
For example, a one-dimensional reduction should be justified by geometry,
anisotropy, end-area share, scale separation, or the absence of axial data.

## Abstract Compression

For each question, compress the same logic rather than listing software steps:

- bottleneck;
- model increment;
- decisive number;
- comparison or mechanism;
- scope.

Example skeleton:

```text
Question N introduces [criterion/mechanism]. The model changes from [old form]
to [new form]. It gives [number with unit] compared with [baseline number].
The difference follows from [mechanism] and implies [decision]. This conclusion
assumes [boundary].
```

Do not include a number unless the body, result artifact, or workbook contains it.
Add one sentence of cross-question synthesis: what the sequence of model
increments establishes as a whole, which comparison supports it, and what regime
limits it. This synthesis can be at the end of the abstract, not necessarily a
separate section.

## Structure Selection

Use the current template and problem type to order sections. These are valid
alternatives, not a universal sequence:

- mechanism-led: conflict -> scale gate -> governing equations -> fields ->
  criterion -> comparison -> sensitivity;
- optimization-led: feasibility criterion -> decision variables/constraints ->
  dimension reduction -> solver -> cross-validation -> trade-off;
- geometry/search-led: coordinates -> recurrence -> collision/failure criterion
  -> search bound -> precision -> result;
- statistical/evaluation-led: estimand -> data defects -> identification ->
  estimator -> uncertainty -> robustness.

Explain any structural deviation in `PAPER_STRUCTURE_PLAN.md`; do not hide it by
using familiar headings that do not serve the argument.

## Review Questions

Before accepting a section, answer:

- Does the opening state a conflict or claim rather than announce a task?
- Is the reduced model justified before equations?
- Is each number interpreted through comparison and mechanism?
- Does every major claim have an alternate choice or counterfactual?
- Does sensitivity target a parameter that can change the decision?
- Is each limitation tied to a bias direction or valid regime?
- Can a reader tell what would make the conclusion wrong?

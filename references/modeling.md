# Stage 2: Modeling

## Goal

Turn the problem specification into a mathematically complete, executable model
contract. The report is not a solution narrative yet; it is the definition that
the code and manuscript must obey.

Maintain `work/MATH_WORKLOG.md` as you derive. Record the equation, the
discretization or reduction, the decisive intermediate value, and the check that
confirms it. This is the memory you resume from after a context compaction and
the first place to look when a later number is wrong. See
`references/math-worklog.md`.

## Modeling Sequence

### 1. Assumptions

For every assumption state:

- why it is needed;
- its source or reasoning;
- its mathematical effect;
- how the result changes if it is relaxed;
- whether it is provisional.

Do not add a conventional assumption that contradicts a hard source constraint.

### 2. Notation and units

Use one symbol per quantity. Include dimensions and units. Distinguish:

- decision variables;
- state variables;
- observed data;
- estimated parameters;
- fixed source parameters;
- derived quantities;
- random variables and distributions.

### 3. Per-question model

For each subquestion define:

- objective or estimand;
- constraints and boundary conditions;
- governing equations or statistical model;
- algorithm and stopping rule;
- expected output shape;
- numerical tolerances;
- validation and sensitivity tests.

For optimization, include feasibility checks. For differential equations, include
conservation or boundary checks. For prediction, include leakage-free validation.
For evaluation, include weight sensitivity and rank stability.

### 4. Solvability review

Check:

- dimensions and units;
- degrees of freedom;
- identifiability;
- parameter bounds;
- constraint consistency;
- numerical conditioning;
- computational budget;
- edge cases and infeasible cases.

If the model cannot be solved or identified, return to the modeling definition.
Do not hide this with an arbitrary default value.

### 4.1 Model-selection rationale

Before implementation, write:

- why the proposed reduction or dimension is valid;
- which competing model or criterion is reasonable;
- what evidence would make the chosen model fail;
- which parameter uncertainty could change the conclusion.

This rationale belongs in the paper, not only in planning notes.

### 5. Validation design

Prefer evidence that can falsify the claim:

- residual and calibration diagnostics;
- out-of-sample or temporal holdout;
- baseline comparison;
- ablation;
- sensitivity analysis;
- stress tests;
- convergence and feasibility certificates;
- randomized seeds and uncertainty intervals.

Record the acceptance condition before seeing the result when practical.
Add at least one sensitivity, alternate-criterion, or counterfactual scenario
that tests whether the main conclusion is stable.

### 6. Model contract

Write `model/MODEL_CONTRACT.json` so implementation can be checked mechanically.
Each question should expose objectives, variables, parameters, equations,
constraints, algorithm, expected outputs, validation, and limitations.

## Readiness Gate

The model stage passes when:

- all subquestions have a defined estimand or objective;
- assumptions and parameters have provenance;
- equations are dimensionally consistent;
- every required capability has a validation method;
- infeasible or ambiguous cases have an explicit treatment;
- the model can be implemented without inventing new constraints.

## Output Template

```markdown
# Modeling Report
## Assumptions
## Notation and units
## Data processing
## Model for Q1
## Validation for Q1
## Model for Q2
## Validation for Q2
## Cross-question consistency
## Sensitivity and robustness
## Limitations
## Implementation handoff
```

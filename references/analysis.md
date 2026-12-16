# Stage 1: Problem Analysis

## Goal

Convert the original problem into an auditable specification. This stage decides
what must be answered, which data are authoritative, which constraints are hard,
and what evidence would count as a valid answer.

## Input Priority

1. Official problem files supplied by the user.
2. Official clarifications, errata, templates, and submission rules.
3. Extracted OCR or converted text.
4. The user's restatement, clearly labelled as secondary.

When OCR and an original page disagree, the original page wins. If only a derived
text is available, record that limitation.

Before building the fact table, parse the current competition rules and template.
Create `analysis/COMPETITION_REQUIREMENTS.json` and complete
`PROBLEM_FORMULATION.md` using `references/problem-formulation.md`. Generic
modeling conventions are fallbacks, not official requirements.

Also create `analysis/FORMAT_AUTHORITY.json`. It remains `blocked` until the user
answers the concrete format questions or supplies the current template or
organizer rules. Analysis may proceed while it is blocked; manuscript drafting
and PDF compilation may not.

## Procedure

### 1. Source map

Identify every problem file, dataset, template, and clarification. Compute hashes
for originals. Record page ranges for each question. If one document contains
multiple problems, select the intended problem explicitly.

### 2. Literal reconstruction

For each question record:

- requested deliverable;
- known inputs and units;
- unknowns to estimate or optimize;
- explicit constraints;
- background that is context rather than a hard constraint;
- dependencies on earlier questions;
- ambiguity and the smallest defensible interpretation.

Do not turn an illustrative method into a mandatory method unless the statement
requires it.

### 3. Fact table

Create `PROBLEM_FACTS.json`. Every numeric or categorical constraint that changes
the answer needs:

- id, name, value, unit;
- exact source file and locator;
- short verbatim quote;
- affected question;
- derived-unit formula when applicable.

Keep original and derived values distinguishable. Do not mix estimates into
official parameters.

### 4. Data assessment

For each dataset record:

- file path, hash, row/file count, columns, types, units;
- missingness, duplicates, impossible values, outliers;
- train/validation/test split and label availability;
- leakage risks;
- transformations and their inverse, if any.

Use samples for large data rather than loading everything into context.

### 5. Question decomposition and capability map

For each subquestion define:

- input, decision or target;
- model family candidates;
- required outputs;
- validation method;
- failure condition;
- dependency on other questions.

Also identify the modeling bottleneck of each question. The paper should later
explain why the previous model is insufficient and exactly what new equation,
condition, criterion, or algorithm is introduced.

For each question, record the observable criterion and a falsification test. A
question is not researchable if no possible result could show the proposed answer
or mechanism to be wrong.

`CAPABILITY_CHECKLIST.json` must contain observable checks. Good:

```text
Q2-C3: The optimizer returns a feasible schedule; all constraint residuals are
<= tolerance and the objective is recomputed from the schedule.
```

Weak:

```text
Q2-C3: The algorithm is good.
```

### 6. Modeling route and figure plan

Choose a primary route and at least one credible validation. Record rejected
alternatives only when their limitations matter. Plan figures only when they
carry evidence:

- data quality and distribution;
- model fit, residuals, uncertainty;
- comparison against a baseline;
- sensitivity or robustness;
- optimization feasibility and convergence;
- process, architecture, or solution flow.

Avoid decorative figures with no analytical role.

### 7. Readiness gate

Do not start modeling until you can answer:

- What exactly is requested for every question?
- Which values and conditions are official?
- Which data are used, and how are they validated?
- Which claims will need executable evidence?
- What would make each answer fail?
- Which ambiguities remain, and how are they bounded?
- Which scale estimate, symmetry, or constraint justifies the intended model?
- Which alternative model or criterion would be a meaningful comparison?

## Output Template

Use stable English headings even when the prose is Chinese:

```markdown
# Problem Analysis
## Problem understanding
## Scope and source map
## Subproblems
## Data assessment
## Assumptions and ambiguities
## Variables and notation
## Modeling routes
## Validation strategy
## Figure plan
## Capability map
## Open issues
```

# Paper Structure Selector

Competition rules and the supplied template have highest priority. This file is
a decision aid for choosing emphasis inside those constraints, not a universal
section list.

## Priority Order

1. User-supplied official rules, template, cover, anonymity, page limit, and
   submission format.
2. Problem-specific required outputs and data artifacts.
3. The argument needs of the selected model family.
4. Generic academic-paper conventions as a fallback only.

Extract rules with `scripts/requirements_parser.py`. If a requirement is not
found, mark it unresolved; do not invent an official rule. Pass an explicit
source class such as `official_current`, `regional`, or `template`. Keep the
class attached to every extracted requirement.

There is no universal body-page target for a modeling paper. Papers may be much
shorter or longer depending on the evidence the problem requires. A numeric body
limit is binding only when it comes from the current supplied rules or a higher
authority explicitly adopted by those rules.

When the supplied cap is 30 body pages, treat roughly 27--30 pages as an advisory
maturity band for a complex multi-question paper, provided the content earns the
space. The lower edge is 90% of the cap and is not a rule. A 19--21 page body in
this setting should trigger a check for compressed derivation, thin assumptions,
missing counterfactuals, shallow mechanism interpretation, absent generalization,
and result-only figures before accepting it as mature.

## Generic Problem Types

Use `assets/PROBLEM_TYPE_CATALOG.json` as a starting classifier. It contains
mechanism/dynamic geometry, decision under uncertainty, resource optimization,
stochastic geometry, prediction/control, inverse measurement, longitudinal risk,
network simulation, and pose-kinematics prediction. A paper may combine types.

Classify from the actual question verbs, outputs, data, and validation demands,
not from the problem letter. After classification, generate a draft with:

```text
paper_structure.py plan --problem-type <type> --question-count <n>
```

The generated plan is a role contract, not a mandated chapter list.

## Structural Archetypes

| Problem emphasis | Usually foreground | Evidence that must appear | Avoid |
|---|---|---|---|
| Mechanism/process | assumptions, scale analysis, governing equations, boundary conditions | profiles, conservation, sensitivity | jumping to solver details before model justification |
| Prediction/classification | data construction, leakage control, baseline, error decomposition | out-of-sample errors, calibration, uncertainty | reporting only one aggregate score |
| Optimization/decision | objective, constraints, feasibility, decision variables | baseline schedule, residuals, scenario trade-offs | claiming optimality without solver status or proof |
| Evaluation/ranking | indicator system, normalization, weighting rationale | rank stability, weight sensitivity, alternative aggregation | hiding subjective weights |
| Design/control | requirements, design variables, state/control constraints | feasibility, robustness, failure cases | treating one simulation as universal proof |
| Statistical inference | estimand, identification assumptions, sampling | uncertainty intervals, diagnostics, alternative model | significance-only narrative |

## Adaptive Section Plan

Before drafting, create `PAPER_STRUCTURE_PLAN.md` with:

- required sections extracted from official sources;
- optional sections selected for the problem type;
- the role of each section;
- the claim each section must establish;
- which figure/table supports it;
- where the generalization boundary is stated.
- where one overall technical-route figure shows how the questions connect.

After compilation, run:

```text
paper_structure.py audit --input paper/main.pdf --problem-type <type> --requirements analysis/COMPETITION_REQUIREMENTS.json --benchmark assets/PAPER_STRUCTURE_BENCHMARKS.json
```

The page limit in this audit comes only from the requirements record. The
benchmark body length and visual density are maturity observations and must not
be reported as rule violations.

Use the familiar sequence only when it serves the argument:

```text
problem framing -> assumptions and scope -> model formulation -> solution
-> evidence and results -> comparison/sensitivity -> limitations -> references
```

For some tasks, validation must appear before the main result; for others, a
baseline or data audit belongs near the front. Preserve a coherent evidence
order rather than forcing a fixed chapter count.

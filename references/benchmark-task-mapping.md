# Benchmark Task Mapping

Use this reference when learning writing from official or user-supplied
benchmark papers. The unit of learning is not "a good paragraph". The unit is a
mapping from a task demand to a transferable rhetorical operation.

## Evidence Standard

- Do not call a move "common" from one paper. Use at least three works from the
  same problem, or two sources representing different problem types, and record
  each source separately.
- A single-source observation is `provisional`. It may inspire a hypothesis but
  must not become a fixed writing rule.
- Record the source ID, competition/year/problem, the task demand, the model or
  criterion increment, the abstract and assumption moves, validation evidence,
  weaknesses, and the abstract operation that can be reused.
- Excellent papers can contain weak writing. Learn both the successful move and
  the failure. Do not turn award status into a universal template.
- Transfer operations, not sentences, examples, values, or visual layouts.

## Mapping Template

| Source IDs | Task demand | Decision/criterion | Model increment | Abstract move | Assumption move | Validation/evidence | Weakness | Transferable operation |
|---|---|---|---|---|---|---|---|---|

## Cross-Problem Examples

These examples are prompts for writing design, not a required section order.

| Problem context | Task demand | Writing operation |
|---|---|---|
| Geometric motion along a spiral | Obtain positions and velocities | Put coordinate definitions and recurrence relations at the center; make the geometry produce the algorithm. |
| Collision detection | Determine the first collision time/state | Define a computable distance or event criterion, bound candidate regions, then solve within that bound. |
| Minimum feasible pitch | Find an optimal geometric parameter | Introduce decision variable and feasible set before discussing the optimizer; report search interval and precision. |
| Interception with one launcher and one projectile | Evaluate an effective interval under a policy | Translate geometry into a continuous time-domain criterion and show how the interval is found. |
| Interception optimization | Choose heading, speed, launch time, and detonation time | State all decision variables and constraints; cross-check the optimizer with an independent method. |
| Multi-agent assignment | Allocate agents and schedule actions | Justify a decomposition or interception-point reduction before presenting the high-dimensional solver. |
| Coupled heat and moisture drying | Predict fields, full-field endpoint, and shrinkage endpoint | Build a unified governing model, add one mechanism or criterion per question, compare surrogate criteria, and decompose competing effects. |

## Observations From the Local Corpus

The local benchmark set supports the following cautious observations:

- Strong abstracts usually contain a scientific progression, not only a list of
  methods. Sequential problem paragraphs recur, but the stronger examples explain
  what each new mechanism or criterion means.
- A key dimensional-reduction assumption is stronger when supported by geometry,
  scale, data availability, or parameter identifiability. Some award-winning
  papers still use terse assumption lists, so terseness should be diagnosed by
  consequence rather than banned mechanically.
- Full-field criteria, alternate baselines, counterfactual decomposition, and
  validation are problem-specific moves. They should be introduced because the
  task requires them, not copied as decorative sections.
- Papers can be long because of procedural narration. Length alone is not proof
  of depth; the useful measure is whether paragraphs contain modeling decisions,
  comparisons, mechanisms, and boundaries.

## Conversion to a Writing Brief

For every learned move, write a local operation:

```text
Task demand:
Naive answer or decision:
Observable criterion:
Model increment:
Expected mechanism/result:
Required comparison:
Falsification or boundary:
Evidence artifact:
```

Then place the operation in `assets/PAPER_ARGUMENT_PLAN.md`. Do not paste source
prose into the plan.

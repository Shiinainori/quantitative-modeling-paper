# Stage 3: Implementation and Results

## Goal

Implement the model contract reproducibly, preserve raw outputs, and verify that
the implementation actually realizes the claimed capability.

Before editing code, read the matching entry in `work/MATH_WORKLOG.md`, then
compare the implemented discrete operator term by term with the recorded
equation, and append the code anchor and result. A passing mass balance or grid
study does not prove the operator matches the formula. See
`references/math-worklog.md`.

## Project Structure

Prefer a small explicit package:

```text
code/
  README.md
  main.py
  config.py
  data.py
  model.py
  solve.py
  validate.py
  tests/
```

Do not over-abstract a short project. Keep entry points stable and paths relative
to an explicit project root.

## Execution Rules

- Record the exact command, interpreter, package versions, start/end time, exit
  code, and output files.
- Seed all stochastic procedures and record the seed.
- Save machine-readable results before writing prose.
- Keep result keys stable and semantic.
- Never print large arrays into the conversation; write artifacts and print
  concise summaries.
- Treat infeasible or failed cases as real statuses, not success-shaped output.
- Cache expensive steps only when cache validity and invalidation are explicit.

## Validation

Implement checks at three levels:

1. **Data**: schema, missingness, ranges, units, split integrity, leakage.
2. **Numerical**: convergence, residuals, feasibility, conservation, stability.
3. **Capability**: for each checklist item, run the described falsifiable check.

Save `audit/CAPABILITY_AUDIT.json` with one record per required capability:

```json
{
  "id": "Q1-C1",
  "required": true,
  "status": "pass",
  "evidence": ["RESULTS.json#/questions/Q1/metrics/..."],
  "observed": {},
  "acceptance": {},
  "notes": ""
}
```

Allowed statuses are `pass`, `fail`, `pending`, and `not_applicable` with a reason.

## Results

`RESULTS.json` is the numeric authority. `RESULTS.md` is a human-readable summary
and must not contradict it. For every reported number in the paper, retain:

- result key;
- generating command;
- source artifact;
- rounding or display rule;
- unit.

Also save evidence needed for paper-level argument:

- baseline or reduced-model comparison;
- alternate criterion or counterfactual scenario;
- sensitivity or robustness runs;
- conservation or closure check;
- mechanism decomposition where two effects can oppose each other.

## Re-run Check

Before leaving this stage, rerun the documented command from a clean-enough state.
Confirm that required outputs are regenerated and that values match within the
stated tolerance. If full recomputation is too expensive, provide a smaller
deterministic smoke test plus the last full-run receipt.

## Readiness Gate

The stage passes when:

- the documented command runs;
- all required result files exist;
- no required capability is `fail` or `pending`;
- result statuses are truthful;
- `RESULTS.json` and `RESULTS.md` agree;
- a reviewer can trace each headline number to a key and command.

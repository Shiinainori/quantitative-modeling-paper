# Math Worklog: Agent-Facing Derivation Memory

`work/MATH_WORKLOG.md` is not part of the paper and must never be pasted into the
manuscript. It is a durable, append-only record that lets an agent recover the
mathematical state after a long context injection, a context compaction, or a
restart, and lets it relocate the exact step that produced a wrong number.

Read it at the start of any resumed modeling or implementation turn. Read the
entries for the question you are editing before you touch its code.

## When to Write

Write or extend an entry whenever you:

- derive or reduce a governing equation;
- choose a discretization, stencil, grid, time step, or boundary condition;
- implement a formula in code;
- obtain a decisive intermediate value, residual, or convergence result;
- find, suspect, or correct an error.

Record the step before moving on. Do not batch a whole question into one entry at
the end; the point is to survive an interruption in the middle.

## Entry Format

Each entry is a level-2 heading with an `MW-` identifier, followed by fields.
Keep the newest entry at the bottom. Never rewrite history: append a `revision`
line or a new entry.

```markdown
## MW-012 | Q4 | cylindrical moving-boundary flux

- equation: dC/dt = (1/s) d/ds (s D dC/ds)
- discretization: cell-centered FVM, faces at s_{i+1/2}, implicit Euler
- code: code/solve_drying.py:295-327
- intermediate: face area factor s_{i+1/2} applied; flux residual 3.1e-9
- check: mass balance closes to 1e-8 over 200 steps; grid 21/41 nodes agree
- status: verified
- revision:
```

Field rules:

- `equation`: symbolic equation, recurrence, or objective actually implemented.
- `discretization`: scheme, stencil, grid, step, and boundary handling. Use
  `n/a` only for a pure algebraic derivation.
- `code`: `path/file.py:line` (a range is allowed) or `n/a`. The path must exist
  when the entry is checked.
- `intermediate`: the decisive number, residual, or state that a later step
  depends on. This is what lets a compacted context resume without recomputing.
- `check`: the unit, conservation, convergence, or baseline check and its result.
- `status`: `pending`, `verified`, `suspect`, `refuted`, or `fixed`.
- `revision`: required when status is `suspect` or `refuted`; state the
  correction and the new evidence. Leave empty otherwise.

## Status Discipline

- `pending`: written before the check ran.
- `verified`: the check ran and passed; record the actual number.
- `suspect`: a value or operator disagrees with the formula or another check.
- `refuted`: the step is known wrong; the paper or code must be repaired.
- `fixed`: the correction is implemented and rechecked.

When a result changes, append a new entry that cites the old `MW-` id in its
title or `revision` line. Never delete the wrong value; the diff between the two
entries is the audit trail.

## Error Relocation

To find where a wrong number entered:

1. Search the worklog for the result key or value.
2. Walk back through `intermediate` fields to the first value that disagrees
   with an independent check.
3. Open the referenced `code` location and compare the implemented operator with
   the recorded `equation`.
4. If they disagree, mark the entry `suspect`, append the correction, and only
   then edit the code.

A mass-balance or grid-convergence pass does not prove the operator matches the
equation. Always compare the discrete operator term by term with the recorded
symbolic form.

## Enforcement

`workflow_check.py` requires `work/MATH_WORKLOG.md` in integrated workspaces at
the modeling and implementation stages. It checks that at least one entry
exists, that equation/code/check/status are present, that code paths resolve,
that statuses are valid, that suspect or refuted entries carry a revision, and
that at least one entry is `verified`. The Z3 math-proof gate lists the worklog
as a required input, so the reviewer must bind and inspect it.

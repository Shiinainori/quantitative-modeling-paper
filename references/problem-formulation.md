# Problem Formulation

The analysis is not ready when it merely restates the prompt. It is ready when
the paper can explain why the obvious calculation is insufficient and what
observable result would settle the question.

## Question Ladder

For each subquestion, complete this ladder:

1. **Context**: which physical, economic, biological, or operational process is
   being represented?
2. **Conflict or gap**: what fails under the obvious calculation, aggregate,
   steady-state assumption, or standard formula?
3. **Decision object**: what must be predicted, estimated, selected, scheduled,
   designed, classified, or explained?
4. **Observable criterion**: which quantity, threshold, loss, error, feasibility
   residual, or stopping rule decides whether an answer is acceptable?
5. **Minimal representation**: which variables and constraints must be retained?
6. **Model increment**: what changes from the previous subquestion, and why?
7. **Alternative**: which simpler model, criterion, or baseline is compared?
8. **Falsification**: what result would contradict the proposed mechanism?
9. **Boundary**: under which scale, data, or assumption does the conclusion stop
   being valid?

Write these as a concise narrative, not as a checklist in the final paper. The
checklist is an internal reasoning aid.

## From Prompt to Researchable Question

Weak:

```text
Question 3 asks for the drying time.
```

Better:

```text
Because the requirement is that every location must fall below the moisture
threshold, a surface or cross-sectional mean criterion can terminate too early.
The researchable question is therefore when the full-field maximum first crosses
the threshold, and which internal mechanism controls that lag.
```

The second version identifies a failure mode, defines a criterion, and predicts
a mechanism that can be checked against radial profiles.

## Decomposition Rules

- Decompose by a change in mechanism, constraint, observable, or decision, not
  merely by “part 1, part 2, part 3.”
- Later subquestions should inherit a shared model and state exactly what is
  added, relaxed, or replaced.
- If two subquestions only change a parameter value, combine them in the paper
  unless the competition requires separate answers.
- Record dependencies and circularities. If Question 4 needs a radius that
  Question 3 predicts, say whether the coupling is one-way or simultaneous.

## Common Failure Modes

- Starting with a named algorithm before stating the problem it solves.
- Treating an illustrative method in the prompt as mandatory.
- Defining an objective only after seeing which method is convenient.
- Using an average because it is easy to compute when the task requires a
  worst-case or every-location condition.
- Calling a result “good” without a baseline, tolerance, or physical mechanism.
- Hiding ambiguity instead of recording a bounded interpretation.
- Writing “future work can improve the model” without naming the bias direction.

## Review Gate

Run `scripts/problem_formulation_check.py` on the analysis note. A lexical pass
does not prove depth; manually verify that each detected move contains a concrete
quantity, condition, or decision. Do not add empty phrases just to satisfy the
checker.

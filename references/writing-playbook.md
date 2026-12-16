# Competition Paper Writing Playbook

Use this playbook after the numerical evidence is stable. Its purpose is to turn
an artifact report into a paper with a defensible argument.

First parse the current rules and template, then read
`references/structure-selector.md`. Complete `PAPER_STRUCTURE_PLAN.md` so section
order follows the present competition and problem type rather than a remembered
template. Complete `PROBLEM_FORMULATION.md` before `PAPER_ARGUMENT_PLAN.md`.

## 1. Start With a Thesis, Not a Section List

State the paper's central technical claim in one sentence:

```text
For [problem class], [modeling choice] explains [phenomenon] while satisfying
[constraint], and its advantage over [alternative] is [evidence].
```

The paper must answer:

- What is difficult about the problem?
- Why is a simple average, one-shot calculation, or standard formula insufficient?
- What unified representation connects all subquestions?
- What changes at each subquestion, and why?
- What result would prove the model wrong?

Do not begin with “this question asks us to calculate X.” Begin with the concrete
failure of the naïve calculation, the observable criterion, and the model
increment that resolves it. See `references/problem-formulation.md`.

Every question should have an "increment" statement:

```text
Question N adds [new physics/constraint/criterion].
Therefore [equation/boundary/algorithm] changes from [previous form] to [new form].
The consequence is [mechanism and expected result].
```

Do not let each question become an unrelated mini-paper.

## 2. Required Argument Spine

Before drafting, complete `assets/PAPER_ARGUMENT_PLAN.md`. For each question,
record:

- bottleneck;
- model decision and rejected alternative;
- governing mechanism;
- evidence artifact;
- validation or falsification test;
- comparison or counterfactual;
- interpretation;
- boundary and limitation;
- section/figure/table where the claim appears.

If a row cannot be filled from real artifacts, do not invent prose. Return to
modeling, coding, or analysis.

## 3. Analysis Must Justify the Model Before Equations

Before introducing the governing equation:

1. estimate scales: length/radius ratio, diffusion time, convection time,
   dimensionless groups, expected dominant direction;
2. explain why the proposed reduction or closure is appropriate;
3. state what would invalidate that choice;
4. only then write the equation.

Weak:

```text
The temperature satisfies the heat equation.
```

Stronger argument:

```text
The radial diffusion time is much shorter than the axial time at the
mid-section, while the cylinder length is much larger than its radius.
Therefore the central section is treated as axisymmetric and axial gradients
are neglected over the reported time window.
```

This is a paper argument, not a declaration of the software pipeline.

## 4. Assumptions: Scientific Simplification, Not an Audit List

An assumption section explains the model's domain. For each assumption that can
change an equation, criterion, or decision, record:

- the problem, data, geometry, or scale evidence that permits the simplification;
- the term, degree of freedom, parameter, or boundary being removed;
- the effect on the model and interpretation;
- the expected bias direction or valid regime.

Short lists are acceptable for genuinely simple items. Do not mechanically turn
every assumption into a long paragraph. Do require a dedicated justification for
assumptions that determine dimensional reduction, boundary closure, parameter
identifiability, or the interpretation of the main result.

Remove internal process language such as "verifiable and traceable", "quality
gate", "processing loop", or "the result file proves the assumption". These
phrases describe the author's workflow, not the science.

## 5. Abstract and Whole-Paper Emphasis

For a Chinese modeling competition, a question-by-question organization is often
appropriate, but it is not the only valid form. Put a problem-specific thesis
before or within the opening and make a cross-question synthesis visible near the
end unless the current rules or paper length make that impossible.

Each question paragraph should include:

1. the actual question-specific bottleneck or new mechanism;
2. the method/equation increment;
3. one or two decisive numbers;
4. what the numbers mean, why they occur, or how they compare with an
   alternative criterion.

Do not write only:

```text
For Question 2, we use the variable-property model. At 3 h the center is X and
the surface is Y.
```

Also state the mechanism:

```text
The surface dries faster because ..., while the temperature is controlled by ...
```

The abstract must not contain a number that cannot be traced to the body,
result JSON, workbook, or figure.

An abstract is still weak when every question reports a method and number but no
question changes the criterion or mechanism and no synthesis spans the paper.
The failure is not the phrase "Problem N"; it is reasoning by task narration.

When the supplied rules and template permit emphasis, the abstract is only the
first emphasis layer. Add short bold anchors in the body at decisive assumption
consequences, core equation terms or constraints, main results and comparisons,
validation or failure conditions, and generalization boundaries. Bold the
shortest semantic unit, not whole sentences, paragraphs, headings, method names,
or every metric. Cover the argument roles that occur; do not force a fixed number
of bold spans into every section. If emphasis is prohibited, record the rule and
use structural hierarchy instead.

## 6. Results: Number -> Meaning -> Mechanism -> Consequence

Do not stop after a table or figure. For every important result, write:

1. **Observation**: what changed, by how much, at which location/time;
2. **Comparison**: compared with which baseline, previous question, alternate
   criterion, or counterfactual;
3. **Mechanism**: why this difference follows from the model;
4. **Consequence**: what it implies for the next question or engineering
   decision;
5. **Boundary**: when the statement may fail.

Example logical form:

```text
At time t, quantity A is X, whereas B is Y. The difference is Z.
This pattern is consistent with mechanism M: ...
It implies that ...
The conclusion is limited to condition K.
```

### Figure/Table Rule

Figures and tables are evidence, not the grammatical subject of the paper.
Before a figure/table, state the claim or question that makes it necessary.
After it, explain the key comparison and mechanism. Avoid consecutive blocks of
figures/tables with no argument between them.

Do not use phrases such as:

- "图X展示了……从图中可以看出……"
- "如表X所示，我们的结果最好" without quantity or explanation.

Prefer:

- "在……条件下，A 比 B 高 X%（图 N），说明……"
- "改用替代判据后，终点提前 Y h，但中心仍高于阈值（表 N），因此……"

## 7. Compare Something

Every paper should contain at least one meaningful comparison. Choose from:

- previous question as a reduced model;
- alternate criterion such as surface/mean/full-field thresholds;
- fixed-domain versus shrinking-domain model;
- constant-property versus variable-property model;
- baseline method, solver, mesh, or time step;
- counterfactual scenario;
- parameter sensitivity.

A result that is only described is not yet a contribution. A result becomes a
contribution when the paper explains what would happen under a different
reasonable choice.

## 8. Sensitivity and Robustness

Do not treat sensitivity as a decorative extra. Identify the parameters or
assumptions most likely to alter the conclusion:

- transfer coefficients;
- boundary switch time;
- material formula choice;
- diffusion coefficient scale;
- mesh/time tolerance;
- shrinkage reconstruction;
- full-field versus averaged criterion.

Report:

- perturbation or scenario;
- effect on endpoint/ranking/decision;
- direction of effect;
- threshold where the conclusion changes;
- which uncertainty is dominant.

## 9. Discussion and Limitations

Limitations must be connected to the results:

- What is omitted?
- In which direction could it bias the result?
- At which time/condition does the bias become important?
- Which conclusion remains valid anyway?
- What additional evidence would remove the limitation?

Avoid generic self-defense such as "the model has some limitations and can be
improved in future work". Name the limitation and its consequence.

## 10. Literature Use

Use literature to support:

- method choice;
- data/property assumptions;
- comparison with established results;
- known failure modes.

Do not add references only to increase count. Do not cite a title based on
memory. Every citation must match a verified provider record and genuinely
support the sentence.

Prefer a small number of relevant, verified sources over a large decorative
bibliography.

## 11. Language Hygiene

Remove internal workflow and audit language from the paper:

- no skill/file/result-manifest names;
- no "quality gate", "capability audit", "internal pipeline", "evidence chain";
- no software instructions or check-list language;
- no meta-description of the writing process;
- no "the model is validated by the checker" without scientific meaning.

Replace internal process statements with scientific statements:

| Internal wording | Paper wording |
|---|---|
| 结果文件已生成 | 结果见表 X |
| 能力验收通过 | 约束残差小于 tolerance |
| 质量门无错误 | 粗细网格最大差为 X |
| 口径 | 定义、判据、计算方式 |
| 兜底 | 缺省处理、保守取值 |
| 闭环修正 | 迭代修正、反馈校正 |
| 可检验、可追踪的假设 | 题设或数据允许的具体简化及其影响 |
| 结果产物 | 表 X、图 Y 或具体数值 |

## 12. Section-Level Review Questions

Before accepting a section, ask:

- Does the first paragraph state the question or claim?
- Is every equation introduced by a modeling reason?
- Is every important number interpreted?
- Is there a comparison or alternative?
- Is uncertainty or scope stated?
- Does the section prepare the next one?
- Can any paragraph be replaced by "the result is correct" without losing
  information? If yes, delete or deepen it.

## 13. Benchmark Observations

Across the sampled A-question papers, several repeated moves are useful:

- a unified governing model followed by question-specific increments;
- dimensional reduction or time-scale justification before equations;
- full-field criteria rather than convenient averages;
- explicit comparison of alternate criteria;
- mechanism decomposition when two effects oppose each other;
- conservation, residual, and closure checks as scientific evidence;
- sensitivity analysis tied to a controlling parameter;
- limitations expressed as conditions and bias directions.

Treat these as multi-source observations, not a mandatory section template. Some
award-winning papers also contain terse assumption lists or procedure-heavy
sections; record and avoid those weaknesses. Do not copy sentences or values.
Transfer only the argumentative operations that fit the current task.

## 14. Appendices: Reproducibility Record, Not a Work Log

Use one concise lead paragraph to identify the implementation language, core
libraries, and the material supplied below. Organize subsections by question or
mathematical function. Keep code comments near the logic they explain, and state
the purpose of important inputs, outputs, and supplemental results.

Read the appendix as a reviewer would. A reader should be able to inspect the
computation, not reconstruct the author's workflow. Remove audit directories,
compile or similarity reports, workflow receipts, quality-gate language, prompts,
chat transcripts, and directives such as `if the main text later needs ...` or
`do not cite from memory`. If the supplied competition requires complete code,
keep it complete and follow its formatting rule without adding internal process
records.

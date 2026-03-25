# Quality Capability Boundary

---

## Role

`quality` owns executable proof: test, lint, build, and repo-local OpenSpec validation
contracts that demonstrate changes are safe and complete.

---

## Primary Invariant

`quality` answers questions about executable proof: which evidence must exist, which
lanes must run, and how validation proves that a change is safe and complete.

---

## Routing Question

Use `quality` when the main rule is about tests, lint, builds, repository-local OpenSpec
validation, gate execution, or evidence thresholds.

---

## Sub-capability Registry

| Sub-capability         | Owns when...                                                                                                          | Hand off when...                                                                          | Historical Aliases     |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ---------------------- |
| `proof-baseline`       | the requirement defines mandatory test, lint, build, or coverage baselines                                            | the question is about what the workflow means rather than how it is proved (`governance`) | -                      |
| `proof-lane-execution` | the requirement governs fast paths, batching, hook execution mode, Docker gate startup env resolution, or lane safety | the question is about static import or package boundaries (`architecture`)                | -                      |
| `openspec-validation`  | the requirement validates repo-local completeness, delta parsing, archive hygiene, boundary-doc structure, or live taxonomy consistency | the question is about official lifecycle semantics or taxonomy ownership (`governance`)   | `workflow-validation` |
| `evidence-thresholds`  | the requirement sets thresholds, completeness bars, or evidence visibility expectations                               | the question is about runtime readiness or coordination behavior (`agentic`)              | -                      |

---

## Excludes

- workflow meaning and source-of-truth policy (`governance`);
- static dependency direction and package shape (`architecture`);
- runtime coordination and orchestration behavior (`agentic`).

---

## Promotion Guidance

Promote a quality sub-capability only when it acquires a genuinely separate proof lane,
owner cadence, and failure mode. Do not create a new top-level capability just because a
new checker or threshold appears inside the same proof surface.

---

## Merge Guidance

Keep or merge a concern inside `quality` when the same CI lane and owners still prove it
together, even if the validator targets a different artifact family.

# Quality Capability Boundary

---

## Role

`quality` owns executable proof: test, lint, build, and repo-local OpenSpec validation
contracts that demonstrate changes are safe and complete.

---

## Owns

- coverage, pre-commit, and documentation build baselines;
- validation rules for repo-local OpenSpec completeness and delta parsing;
- execution-mode safety for hook and validator workflows;
- proof-oriented thresholds that establish quality completion.

---

## Excludes

- the meaning of the workflow itself (`governance`);
- static dependency direction and package shape (`architecture`);
- runtime coordination behavior (`agentic`).

---

## Candidate Sub-capabilities

- `quality-baseline`
- `openspec-validation`
- `hook-execution`

---

## Split Triggers

Promote a candidate when it gains its own gate lane, proof artifacts, and change cadence,
for example if OpenSpec validation or hook execution starts evolving independently from the
broader quality baseline.

---

## Merge Triggers

Keep candidates inside `quality` when the same CI lane and owners still prove them together.

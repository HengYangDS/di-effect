# Tasks: CLI Cyclopts Boundary Root Issue Leaves

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-06-02

---

## Change Preparation

- [x] 0.1 Confirm current boundary root issue-check implementations, registry bindings, help lock,
  and no-argument behavior boundaries.
- [x] 0.2 Add OpenSpec runtime-readiness delta for boundary root issue-check leaf pilot expansion.

## Implementation

- [x] 1.1 Migrate `repo.check.boundaries.execution` through a Cyclopts app binding while preserving
  execution-boundary collector behavior.
- [x] 1.2 Migrate `repo.check.boundaries.generic-private-slabs` through a Cyclopts app binding while
  preserving fingerprint cache behavior.
- [x] 1.3 Migrate `repo.check.boundaries.require-callable` through a Cyclopts app binding while
  preserving callable usage scanning behavior.
- [x] 1.4 Migrate `repo.check.boundaries.text` through a Cyclopts app binding while preserving
  fingerprint cache and guidance hint behavior.
- [x] 1.5 Declare the four boundary commands as bounded Cyclopts pilot commands and update registry,
  framework policy, config wiring proof, callable-contract expectations, and pilot/catalog tests.

## Validation

- [x] 2.1 Run focused command, registry, CLI framework, help, smoke, and boundary behavior checks.
- [x] 2.2 Run OpenSpec, docs, skill, layout, and changed-scope policy gates before archive and
  closeout.

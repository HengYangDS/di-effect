# Tasks: CLI Cyclopts Boundary Path Leaf

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-02

---

## Change Preparation

- [x] 0.1 Confirm `execution-surface-private-access` is the remaining boundary path leaf and record
  positional path constraints.
- [x] 0.2 Add OpenSpec runtime-readiness delta for boundary path-leaf pilot expansion.

## Implementation

- [x] 1.1 Migrate `repo.check.boundaries.execution-surface-private-access` through a Cyclopts app
  binding while preserving `PATH ...` scan scope behavior.
- [x] 1.2 Declare the command as a bounded Cyclopts pilot and update registry, framework policy,
  config wiring proof, root issue-check expectations, and pilot tests.
- [x] 1.3 Refresh command help contract projections.

## Validation

- [x] 2.1 Run focused command, registry, CLI framework, help, smoke, and positional callback checks.
- [x] 2.2 Run OpenSpec, docs, skill, layout, and changed-scope policy gates before archive and
  closeout.

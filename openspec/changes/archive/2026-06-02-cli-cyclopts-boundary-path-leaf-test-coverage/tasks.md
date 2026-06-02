# Tasks: CLI Cyclopts Boundary Path Leaf Test Coverage

---

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-06-02

---

## Change Preparation

- [x] 0.1 Reproduce the pre-push changed-tests failure for the old path-scope test.
- [x] 0.2 Add OpenSpec runtime-readiness delta for wrapper/check split test coverage.

## Implementation

- [x] 1.1 Update the focused execution-surface private-access CLI test to patch `_CHECK` while
  invoking `main`.

## Validation

- [x] 2.1 Run focused tests and changed-tests for the path-scope regression.
- [x] 2.2 Run OpenSpec, docs, skill, layout, and changed-scope policy gates before archive and
  closeout.

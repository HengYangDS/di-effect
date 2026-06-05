# Tasks: OpenLineage Command Clock Boundary

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-06

---

## 0. Change Setup

- [x] 0.1 Create OpenSpec change `openlineage-command-clock-boundary`.
- [x] 0.2 Scope the change to the command boundary rather than the OpenLineage adapter.

## 1. Implementation

- [x] 1.1 Pass a core-clock UTC timestamp into the sample OpenLineage event.
- [x] 1.2 Add deterministic command coverage with `FrozenClock`.

## 2. Validation

- [x] 2.1 Run focused tooling and governance OpenLineage tests.
- [x] 2.2 Run formatting, linting, type checks, and OpenSpec validation.
- [x] 2.3 Archive the OpenSpec change and close out the task worktree.

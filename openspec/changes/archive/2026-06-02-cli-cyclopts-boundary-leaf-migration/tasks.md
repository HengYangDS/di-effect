# Tasks: CLI Cyclopts Boundary Leaf Migration

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-02

## 1. Implementation

- [x] 1.1 Convert private import boundary CLI binding to Cyclopts while preserving runner behavior.
- [x] 1.2 Convert private symbol access CLI binding to Cyclopts while preserving runner behavior.
- [x] 1.3 Register both commands as `cyclopts_app` and add them to the pilot authority.

## 2. Specification

- [x] 2.1 Add a kernel delta for semantic-family Cyclopts pilot leaf command bindings.
- [x] 2.2 Validate the OpenSpec change and spec deltas.

## 3. Verification

- [x] 3.1 Add focused Cyclopts entrypoint tests for both migrated commands.
- [x] 3.2 Run focused tests, CLI framework checks, docs/OpenSpec gates, skills gates, and
  changed-scope policy.

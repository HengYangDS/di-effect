# Tasks: CLI Cyclopts Worktree Safety Leaf Migration

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-06-02

## 1. Implementation

- [x] 1.1 Convert primary-branch CLI binding to Cyclopts while preserving repair behavior.
- [x] 1.2 Convert primary-mutation CLI binding to Cyclopts while preserving commit-isolation
  behavior.
- [x] 1.3 Convert single-writer CLI binding to Cyclopts while preserving writer-lease behavior.
- [x] 1.4 Register all three commands as `cyclopts_app` and add them to the pilot authority.

## 2. Specification

- [x] 2.1 Add a kernel delta for worktree safety Cyclopts pilot leaf command bindings.
- [x] 2.2 Validate the OpenSpec change and spec deltas.

## 3. Verification

- [x] 3.1 Add focused Cyclopts entrypoint and framework-contract tests for the migrated family.
- [x] 3.2 Run focused tests, CLI framework checks, docs/OpenSpec gates, skills gates, and
  changed-scope policy.
- [x] 3.3 Archive the OpenSpec change and re-run archive/live-spec gates.

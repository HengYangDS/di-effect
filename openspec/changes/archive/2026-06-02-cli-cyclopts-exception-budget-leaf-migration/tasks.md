# Tasks: CLI Cyclopts Exception Budget Leaf Migration

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-02

## 1. Implementation

- [x] 1.1 Convert exception-budget CLI binding to Cyclopts while preserving runner behavior.
- [x] 1.2 Register the command as `cyclopts_app` and add it to the pilot authority.

## 2. Specification

- [x] 2.1 Add a kernel delta for the exception-budget governance-policy Cyclopts pilot leaf binding.
- [x] 2.2 Validate the OpenSpec change and spec deltas.

## 3. Verification

- [x] 3.1 Add focused Cyclopts entrypoint and framework-contract tests for the migrated command.
- [x] 3.2 Run focused tests, CLI framework checks, docs/OpenSpec gates, skills gates, and
  changed-scope policy.
- [x] 3.3 Archive the OpenSpec change and re-run archive/live-spec gates.

# Tasks: CLI Cyclopts Diff Coverage Leaf Migration

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-02

## 1. Implementation

- [x] 1.1 Convert the diff-coverage CLI binding to Cyclopts while preserving public options.
- [x] 1.2 Preserve config, changed-scope refs, threshold, and JSON logging options.
- [x] 1.3 Register `repo.check.quality.diff-coverage` as `cyclopts_app`.
- [x] 1.4 Add `repo.check.quality.diff-coverage` to the tracked Cyclopts pilot authority.

## 2. Specification

- [x] 2.1 Add a kernel delta for the quality diff-coverage Cyclopts pilot leaf binding.
- [x] 2.2 Validate the OpenSpec change and spec deltas.

## 3. Verification

- [x] 3.1 Add focused Cyclopts entrypoint and framework-contract tests.
- [x] 3.2 Run focused tests, CLI framework/help/smoke gates, docs/OpenSpec gates, skills gates, and
  changed-scope policy.

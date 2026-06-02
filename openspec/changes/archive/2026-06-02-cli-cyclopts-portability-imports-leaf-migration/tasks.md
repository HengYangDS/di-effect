# Tasks: CLI Cyclopts Portability Imports Leaf Migration

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-02

## 1. Implementation

- [x] 1.1 Convert the portability-imports CLI binding to Cyclopts while preserving positional paths.
- [x] 1.2 Preserve `--targets-file`, config, and JSON logging options.
- [x] 1.3 Register `repo.check.portability.imports` as `cyclopts_app`.
- [x] 1.4 Add `repo.check.portability.imports` to the tracked Cyclopts pilot authority.

## 2. Specification

- [x] 2.1 Add a kernel delta for the portability-imports Cyclopts pilot leaf binding.
- [x] 2.2 Validate the OpenSpec change and spec deltas.

## 3. Verification

- [x] 3.1 Add focused Cyclopts entrypoint and framework-contract tests.
- [x] 3.2 Run focused tests, CLI framework/help/smoke gates, docs/OpenSpec gates, skills gates, and
  changed-scope policy.

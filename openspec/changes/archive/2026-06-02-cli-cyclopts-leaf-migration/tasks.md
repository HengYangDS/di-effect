# Tasks: CLI Cyclopts Leaf Migration

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-02

## 1. Implementation

- [x] 1.1 Convert `toolchain_probe` to a Cyclopts app binding while preserving `run(args)`.
- [x] 1.2 Register `repo.openspec.check.toolchain-probe` as a `cyclopts_app`.
- [x] 1.3 Add the migrated command to the CLI framework pilot authority.

## 2. Specification

- [x] 2.1 Add a kernel delta for declared Cyclopts pilot leaf command bindings.
- [x] 2.2 Validate the OpenSpec change and spec deltas.

## 3. Verification

- [x] 3.1 Add focused command behavior parity tests for the Cyclopts entrypoint.
- [x] 3.2 Run focused tests, CLI framework checks, docs/OpenSpec gates, skills gates, and
  changed-scope policy.

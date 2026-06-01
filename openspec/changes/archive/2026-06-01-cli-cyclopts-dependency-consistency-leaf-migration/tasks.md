# Tasks: CLI Cyclopts Dependency Consistency Leaf Migration

---

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-06-01

---

## Change Preparation

- [x] 0.1 Capture the current `repo.check.dependencies.consistency` command shape and dependency
  validation boundary.
- [x] 0.2 Add OpenSpec runtime-readiness delta for the dependency consistency Cyclopts leaf.

## Implementation

- [x] 1.1 Add `repo.check.dependencies.consistency` to the bounded Cyclopts pilot policy and command
  registry.
- [x] 1.2 Convert the dependency consistency check leaf to the governed Cyclopts app pattern.
- [x] 1.3 Update focused dependency, CLI config, pilot, policy, root-help, and help-contract proof
  surfaces.

## Validation

- [x] 2.1 Run focused dependency consistency, CLI framework, CLI config, command-plane pilot,
  root-help, OpenSpec, docs, skill, layout, and policy validation.

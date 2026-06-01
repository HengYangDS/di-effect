# Tasks: Cyclopts Branch Commit Messages Leaf Migration

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-01

---

## Change Preparation

- [x] 0.1 Confirm current Cyclopts pilot policy, registry binding, and commit-message leaf scope.
- [x] 0.2 Add OpenSpec runtime-readiness delta for the commit-message leaf migration.

## Implementation

- [x] 1.1 Migrate `repo.branch.commit-messages` to the existing Cyclopts app runtime.
- [x] 1.2 Declare `repo.branch.commit-messages` as a bounded Cyclopts pilot command.
- [x] 1.3 Preserve config/env precedence for the retained `--range` option.
- [x] 1.4 Update registry, policy, command help, and focused CLI tests for the expanded pilot set.

## Validation

- [x] 2.1 Run focused CLI framework, config, registry, command, help, and smoke tests/checks.
- [x] 2.2 Run OpenSpec, docs, skill, layout, and changed-scope policy gates before archive and
  closeout.

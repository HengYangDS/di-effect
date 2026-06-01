# Tasks: Cyclopts GitLab Governance Leaf Migration

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-06-01

---

## Change Preparation

- [x] 0.1 Confirm current Cyclopts pilot policy, registry binding, and read-only GitLab governance
  leaf scope.
- [x] 0.2 Add OpenSpec runtime-readiness delta for the GitLab governance leaf migration.

## Implementation

- [x] 1.1 Migrate `repo.branch.gitlab-governance` to the existing Cyclopts app runtime.
- [x] 1.2 Declare `repo.branch.gitlab-governance` as a bounded Cyclopts pilot command.
- [x] 1.3 Preserve config/env precedence for retained GitLab observation payload options.
- [x] 1.4 Update registry, policy, command help, and focused CLI tests for the expanded pilot set.
- [x] 1.5 Refresh the tracked CLI help contract lock after the intentional help semantic change.

## Validation

- [x] 2.1 Run focused CLI framework, config, registry, command, help, and smoke tests/checks.
- [x] 2.2 Run OpenSpec, docs, skill, layout, and changed-scope policy gates before archive and
  closeout.

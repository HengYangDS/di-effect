# Tasks: Cyclopts Pilot Leaf Expansion

---

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-06-01

---

## Change Preparation

- [x] 0.1 Confirm current Cyclopts pilot, command-plane registry binding, and help-lock behavior.
- [x] 0.2 Add OpenSpec runtime-readiness delta for bounded Cyclopts pilot expansion.

## Implementation

- [x] 1.1 Migrate `repo.branch.gitlab-admin` to the existing Cyclopts app runtime.
- [x] 1.2 Declare `repo.branch.gitlab-admin` as a bounded Cyclopts pilot command.
- [x] 1.3 Update registry and policy tests for the expanded pilot set.
- [x] 1.4 Refresh the tracked CLI help contract lock after the intentional help semantic change.
- [x] 1.5 Preserve CLI config/env precedence for the migrated Cyclopts command with a shared
  prepared-callback helper.
- [x] 1.6 Extend CLI config wiring policy so Cyclopts config options cannot become inert surfaces.

## Validation

- [x] 2.1 Run focused CLI framework, registry, help, and smoke tests/checks.
- [x] 2.2 Run focused Cyclopts config precedence and CLI config wiring tests.
- [x] 2.3 Run OpenSpec, docs, skill, layout, and changed-scope policy gates before archive and
  closeout.

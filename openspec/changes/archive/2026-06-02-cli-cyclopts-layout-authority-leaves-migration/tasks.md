# Tasks: CLI Cyclopts Layout Authority Leaves Migration

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-02

---

## Change Preparation

- [x] 0.1 Confirm current callable implementation, registry bindings, and bounded layout authority
  leaf scope.
- [x] 0.2 Add OpenSpec runtime-readiness delta for layout authority leaf pilot expansion.

## Implementation

- [x] 1.1 Migrate `repo.check.layout.repo-root`, `repo.check.layout.root-pyproject`,
  `repo.check.layout.tests`, and `repo.check.layout.var` through same-module Cyclopts app
  attributes.
- [x] 1.2 Declare the four commands as bounded Cyclopts pilot commands.
- [x] 1.3 Update command registry, framework policy, and pilot/catalog tests.
- [x] 1.4 Refresh the tracked CLI help contract lock after the intentional option surface change.

## Validation

- [x] 2.1 Run focused command, registry, CLI framework, help, and smoke checks.
- [x] 2.2 Run OpenSpec, docs, skill, layout, and changed-scope policy gates before archive and
  closeout.

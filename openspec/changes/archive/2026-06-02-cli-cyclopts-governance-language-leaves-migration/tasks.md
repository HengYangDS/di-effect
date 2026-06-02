# Tasks: CLI Cyclopts Governance Language Leaves Migration

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-02

---

## Change Preparation

- [x] 0.1 Confirm current callable implementation, registry bindings, and bounded governance
  language leaf scope.
- [x] 0.2 Add OpenSpec runtime-readiness delta for governance language leaf pilot expansion.

## Implementation

- [x] 1.1 Migrate `repo.check.governance.ai-signature-residue`,
  `repo.check.governance.phase-selector-residue`, `repo.check.governance.retired-terms`,
  `repo.check.governance.stage-markers`, and `repo.check.governance.work-tracking-convergence`
  through Cyclopts app bindings.
- [x] 1.2 Declare the five commands as bounded Cyclopts pilot commands.
- [x] 1.3 Update command registry, framework policy, and pilot/catalog tests.
- [x] 1.4 Refresh the tracked CLI help contract lock after the intentional option surface change.

## Validation

- [x] 2.1 Run focused command, registry, CLI framework, help, and smoke checks.
- [x] 2.2 Run OpenSpec, docs, skill, layout, and changed-scope policy gates before archive and
  closeout.

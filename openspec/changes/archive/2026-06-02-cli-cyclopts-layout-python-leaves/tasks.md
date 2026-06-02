# Tasks: CLI Cyclopts Layout Python Leaves

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-02

---

## Change Preparation

- [x] 0.1 Confirm current callable implementations, registry bindings, help lock, and layout check
  behavior boundaries.
- [x] 0.2 Add OpenSpec runtime-readiness delta for layout Python leaf pilot expansion.

## Implementation

- [x] 1.1 Migrate `repo.check.layout.governed-python` through a Cyclopts app binding while
  preserving changed-scope behavior.
- [x] 1.2 Migrate `repo.check.layout.python-blank-lines` through a Cyclopts app binding while
  preserving changed-scope and explicit path behavior.
- [x] 1.3 Migrate `repo.check.layout.package-pyproject` through a Cyclopts app binding while
  preserving package selection behavior.
- [x] 1.4 Declare the three layout commands as bounded Cyclopts pilot commands and update registry,
  framework policy, config wiring proof, callable-contract expectations, and pilot/catalog tests.

## Validation

- [x] 2.1 Run focused command, registry, CLI framework, help, smoke, and layout behavior checks.
- [x] 2.2 Run OpenSpec, docs, skill, layout, and changed-scope policy gates before archive and
  closeout.

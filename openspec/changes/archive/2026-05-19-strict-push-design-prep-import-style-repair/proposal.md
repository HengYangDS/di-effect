# Proposal: Strict Push Design-Prep Import Style Repair

---

## Why

Strict branch publication blocked the dual-rail continuation push because changed design-prep tests
bound concrete module namespaces through parent-package projection imports. The repair must align
the tests with the canonical direct module namespace import style without changing runtime behavior.

---

## What Changes

In scope:

- Replace the affected design-prep test module namespace imports with direct full-module imports.
- Record the strict-push proof-lane expectation for design-prep test module namespaces.

Out of scope:

- Changing design-prep runtime behavior.
- Cleaning unrelated historical import-style findings outside the changed push scope.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-import-style; reuse=extend; change=design-prep tests
  bind concrete design-prep module namespaces through direct full-module imports;
  facet:surface=tests

---

## Impact

- Affected code/tests:

  - `tests/unit/di_effect_tooling/repo/task_branch/test_design_prep_resolutions.py`
  - `tests/unit/di_effect_tooling/repo/task_branch/test_design_prep_slices.py`
  - `tests/unit/di_effect_tooling/repo/task_branch/test_design_prep_terminal.py`

- Interfaces, migrations, or operational risks:

  - Test import style only; no runtime, CLI, provider, or mutation semantics change.

# Proposal: harden-test-support-module-layout-governance

---

## Why

Underscore-prefixed test helper modules such as `tests/_allure.py` are proof-shared support
surfaces, not ordinary private test modules. The previous module-layout target mapping let those
files resolve through the generic `test` context, which allowed public helpers to remain in
`Private Helpers` without a proof failure.

This needs a mechanism-level fix because the failure mode is not file-local. The schema, normalizer,
changed-scope policy, and proof documentation must all agree that test support modules have their
own public/private section contract.

---

## What Changes

In scope:

- Add a dedicated test-support module-layout contract for `tests/_*.py` and `tests/**/_*.py`.
- Preserve `tests/**/__init__.py` as package-boundary context before underscore support targeting.
- Make module-layout rebuild output formatter-stable for test-support scaffolding.
- Promote module-layout policy/tooling changes from changed-only checks to full layout scans.
- Add focused regression tests and proof-baseline specification coverage.

Out of scope:

- Reworking unrelated test package topology.
- Changing ordinary `test_*` module semantics.
- Publishing `task/*` or `integration/*` branches.
- Cleaning up unrelated staged or dirty worktree changes.

---

## Capabilities

### New Capabilities

No new capability identifiers are introduced by this change.

### Modified Capabilities

- `proof-baseline`: subject=test-support-module-layout-governance; reuse=extend;
  change=module-layout proof MUST resolve underscore test support modules through a dedicated
  proof-shared support context, enforce public/private section placement there, keep support
  rebuilds formatter-stable, and force full module-layout scans when module-layout policy or tooling
  changes; facet:surface=schema

---

## Impact

- Affected code/tests:

  - `rules/lint/module_layout.schema.json`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/normalization/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/`
  - `tests/_*.py`
  - `tests/**/_*.py`
  - `tests/unit/di_effect_tooling/repo/module/test_normalization.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/layout/test_module_layout.py`
  - `tests/unit/di_effect_tooling/repo/policy/catalog/step_builder/test_context.py`

- Interfaces, migrations, or operational risks:

  - Existing public test helper names move to `Public API`; private helper names stay in
    `Private Helpers`.
  - Changed-only layout runs become intentionally broader when the module-layout policy or tooling
    surface itself changes.

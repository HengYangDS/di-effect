# Proposal: Enforce Module Namespace Import Style

---

## Why

Repository policy now rejects importing a submodule through its parent package because that shape
turns a concrete module dependency into an implicit package projection. Two tests still used that
older form, so the final policy lane for the decision-record closeout reported import-style warnings
even though runtime behavior was unchanged.

The fix should make the tests express the same boundary that production code is expected to obey:
callers bind module namespaces by importing the concrete module path directly, and reserve
`from module import Symbol` for symbols.

---

## What Changes

In scope:

- Replace the remaining test imports that bind submodule namespaces through parent packages.
- Record the import-style proof requirement so future hygiene fixes remain governed by OpenSpec.
- Validate the changed tests and policy lane.

Out of scope:

- Changing runtime behavior.
- Adding package-root compatibility aliases or forwarding imports.
- Relaxing the import-style policy.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=module-namespace-import-style; reuse=extend; change=proof lanes reject
  parent-package submodule projections and require concrete module namespace imports;
  facet:lifecycle=validation; facet:authority=repo-local

---

## Impact

- Affected tests:

  - `tests/unit/di_effect_cli/test_control_plane_board_tasks.py`
  - `tests/unit/di_effect_cli/test_lease_guardrails.py`

- Interfaces, migrations, or operational risks:

  - No runtime interface changes.
  - The proof lane becomes explicit that module namespace imports must name the concrete module.

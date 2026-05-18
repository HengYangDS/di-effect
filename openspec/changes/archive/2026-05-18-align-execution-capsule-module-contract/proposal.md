# Proposal: align-execution-capsule-module-contract

---

## Why

The strict `dev` synchronization proof failed after the global execution capsule landed because
`di_effect_tooling.repo.autonomy.execution_capsule` imports the transition readiness projection, but
the target module had no declared same-assembly module scope. The command behavior is correct; the
machine-readable dependency contract lagged behind the new dual-rail capsule wiring.

---

## What Changes

In scope:

- Add a narrow transition-pack projection module scope for catalog and readiness projection files.
- Allow the autonomy module scope to consume that read-only projection scope.
- Lock the dependency boundary with unit coverage and rerun focused module-contract proof lanes.

Out of scope:

- Changing transition-pack runtime behavior.
- Broadly governing all transition-pack execution modules.
- Publishing `task/*` or `integration/*` branches.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=module-dependency-contracts; reuse=extend;
  change=Autonomy execution capsules consume transition readiness only through a declared
  transition-pack projection module scope; facet:surface=schema; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/module_dependency_contracts.toml`
  - `tests/unit/di_effect_tooling/repo/module/test_contracts.py`

- Interfaces, migrations, or operational risks:

  - Runtime behavior is unchanged.
  - The new dependency edge is intentionally narrow: autonomy may read transition-pack catalog and
    readiness projections, while broader transition-pack planning, run, workcell, and mutation
    surfaces remain outside this module scope.

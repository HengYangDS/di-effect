# Proposal: CLI Cyclopts Governance Authority Leaves Migration

---

## Why

Cyclopts has moved beyond a theoretical candidate, but governance policy checks still include
read-only leaf commands on the older callable path. The next useful closure is to migrate a small
authority-check cluster that is policy-owned, read-only, and already covered by command-plane
registry, help, smoke, and policy framework gates.

This keeps the replacement path honest: expand the bounded pilot only where command metadata,
runtime behavior, tests, and help contract evidence all agree.

## What Changes

In scope:

- Migrate `repo.check.governance.policy-registry` from callable to the existing Cyclopts app runtime
  while preserving the optional positional registry path.
- Migrate `repo.check.governance.principle-coverage` and `repo.check.governance.principle-registry`
  to Cyclopts apps exposed from the same owner module.
- Declare the three migrated tool ids in the bounded Cyclopts pilot command set.
- Update command registry, policy, focused tests, help contract, and smoke proof for the migrated
  leaves.

Out of scope:

- Global Typer replacement.
- Migration of mutating commands.
- Dependency, Python runtime, or CI template policy changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-governance-authority-leaves; reuse=extend;
  change=read-only governance authority check leaves join the bounded Cyclopts pilot only through
  synchronized policy, registry, help, smoke, and test evidence; facet:surface=cli;
  facet:lifecycle=validation

## Impact

- Policy:

  - `.config/tooling/repo/cli_framework.toml`

- Registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Command modules:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/authority/registry.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/authority/principles.py
    ```

- Tests and locks:

  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_registry_catalog.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `resources/locks/cli-help-contract.lock.json`

# Proposal: CLI Cyclopts Layout Authority Leaves Migration

---

## Why

Cyclopts migration needs to keep moving through real command-plane leaves instead of remaining a
framework discussion. The next useful closure is the layout authority check cluster: four read-only
commands share one implementation module, already participate in policy gates, and can prove the
same public `di-effect` command paths through registry, help, smoke, and tests.

This extends the bounded pilot without changing the root framework or adding public wrapper
surfaces.

## What Changes

In scope:

- Migrate `repo.check.layout.repo-root`, `repo.check.layout.root-pyproject`,
  `repo.check.layout.tests`, and `repo.check.layout.var` from callable bindings to the existing
  Cyclopts app runtime.
- Preserve same-module ownership in `layout/checks.py` by exposing one Cyclopts app per public
  command through command registry `app_attr` bindings.
- Declare the four migrated tool ids in the bounded Cyclopts pilot command set.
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

- `runtime-readiness`: subject=cli-framework-pilot-layout-authority-leaves; reuse=extend;
  change=read-only layout authority check leaves join the bounded Cyclopts pilot only through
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
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/checks.py
    ```

- Tests and locks:

  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_registry_catalog.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `resources/locks/cli-help-contract.lock.json`

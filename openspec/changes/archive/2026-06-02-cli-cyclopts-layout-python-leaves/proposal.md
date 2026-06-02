# Proposal: CLI Cyclopts Layout Python Leaves

---

## Why

Cyclopts migration is now proven for several read-only policy leaves, but the layout Python checks
that every code batch runs still use legacy callable command-plane bindings. Leaving
`governed-python`, `python-blank-lines`, and `package-pyproject` outside the bounded pilot keeps
high-frequency local gates on the old adapter and delays the framework decision evidence the user
has been asking for.

This batch moves a small, coherent layout subset instead of widening to `module-layout`, whose
formatter and schema behavior should stay out of a CLI adapter migration.

## What Changes

In scope:

- Migrate `repo.check.layout.governed-python`, `repo.check.layout.python-blank-lines`, and
  `repo.check.layout.package-pyproject` to Cyclopts app bindings.
- Preserve existing changed-scope behavior for the Python layout leaves.
- Preserve `package-pyproject` package selection through `--package` and `-p`.
- Declare the three tool ids in the bounded Cyclopts pilot command set.
- Update command registry, pilot tests, config wiring proof, callable-contract expectations, and
  help-contract lock.

Out of scope:

- Global Typer replacement.
- Migrating `repo.check.layout.module-layout`.
- Rewriting module-layout schema, normalization, or package pyproject formatting logic.
- Changing Python runtime floor or portability lane policy.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-layout-python-leaves; reuse=extend; change=three
  read-only layout checks join the bounded Cyclopts pilot through synchronized policy, registry,
  help, smoke, and focused test evidence while preserving changed-scope and package selection
  behavior; facet:surface=cli; facet:lifecycle=validation

## Impact

- Policy:

  - `.config/tooling/repo/cli_framework.toml`

- Registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Command modules:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/python/governed_python.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/python/python_blank_lines.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/pyproject/package_pyproject.py
    ```

- Tests and locks:

  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_registry_catalog.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/layout/test_governed_python.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/layout/test_python_blank_lines.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/layout/test_package_pyproject.py`
  - `resources/locks/cli-help-contract.lock.json`

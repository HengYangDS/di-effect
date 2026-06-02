# Proposal: CLI Cyclopts Module Layout Leaf Migration

---

## Why

The CLI framework policy keeps Typer as the active global framework while Cyclopts is proven through
bounded public leaf-command pilots. `repo.check.layout.module-layout` is a central policy gate with
changed-scope and cache semantics, so migrating it as a leaf pilot closes a larger part of the
remaining CLI framework debt without changing the root command plane.

This change migrates only the module-layout check command binding to Cyclopts while preserving the
module-layout checker, target resolution, default changed-scope fallback, cache behavior, and report
rendering.

## What Changes

In scope:

- Convert `repo.check.layout.module-layout` to a Cyclopts app binding.
- Preserve optional positional path arguments.
- Preserve `--changed-only`, `--base`, `--head`, `--cache`, `--no-cache`, and `--cache-path`.
- Register the command-plane tool id as `cyclopts_app`.
- Add the tool id to the tracked Cyclopts pilot authority.
- Add focused Cyclopts entrypoint, registry, config, and framework tests for the migrated command.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Changing module-layout schema, normalization, scan, cache, or report semantics.
- Changing policy-catalog changed-scope construction.
- Changing root command-plane composition.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=Cyclopts pilot leaf command
  bindings can cover the module-layout check when registry declarations, CLI framework authority,
  entrypoint tests, help contracts, changed-scope/cache behavior checks, and runtime command
  execution all agree.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/module_layout.py
    ```

- Tests:

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/cli/layout/test_module_layout_cyclopts_entrypoint.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/layout/test_module_layout.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`

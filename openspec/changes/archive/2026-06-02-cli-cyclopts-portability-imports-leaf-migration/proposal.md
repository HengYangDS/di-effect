# Proposal: CLI Cyclopts Portability Imports Leaf Migration

---

## Why

The CLI framework policy keeps Typer as the active global framework while Cyclopts is proven through
bounded public leaf-command pilots. `repo.check.portability.imports` is a compact policy leaf with
optional path targets and scoped-target file expansion, so it is a useful next pilot after the
quality leaves.

This change migrates only the portability-import check command binding to Cyclopts while preserving
the scanner, cache, scoped-target, and report behavior.

## What Changes

In scope:

- Convert `repo.check.portability.imports` to a Cyclopts app binding.
- Preserve optional positional path arguments and `--targets-file` scoped-target expansion.
- Register the command-plane tool id as `cyclopts_app`.
- Add the tool id to the tracked Cyclopts pilot authority.
- Add focused Cyclopts entrypoint, registry, config, and framework tests for the migrated command.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Migrating `repo.check.layout.module-layout` in the same batch.
- Changing portability-import scan semantics, cache semantics, or report rendering.
- Changing root command-plane composition.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=Cyclopts pilot leaf command
  bindings can cover the portability-import check when registry declarations, CLI framework
  authority, entrypoint tests, help contracts, and runtime behavior checks all agree.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/imports/portability.py`

- Tests:

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/cli/imports/test_portability_cyclopts_entrypoint.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`

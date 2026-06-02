# Proposal: CLI Cyclopts Quality BOM Leaf Migration

---

## Why

The CLI framework policy keeps Typer as the active global framework while Cyclopts is proven through
bounded public leaf-command pilots. `repo.check.quality.bom` is a small quality-gate leaf with one
position-list argument and a scoped-target file option, so it is a useful next pilot for proving
that Cyclopts can preserve nontrivial command-boundary behavior without changing policy semantics.

This change migrates only the BOM/line-ending check command binding to Cyclopts while preserving the
scanner, cache, scoped-target, and report behavior.

## What Changes

In scope:

- Convert `repo.check.quality.bom` to a Cyclopts app binding.
- Preserve positional path arguments and `--targets-file` scoped-target expansion.
- Register the command-plane tool id as `cyclopts_app`.
- Add the tool id to the tracked Cyclopts pilot authority.
- Add focused Cyclopts entrypoint, registry, config, and framework tests for the migrated command.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Migrating the remaining quality checks in the same batch.
- Changing BOM/line-ending scan semantics, cache semantics, or report rendering.
- Changing root command-plane composition.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=Cyclopts pilot leaf command
  bindings can cover the quality BOM check when registry declarations, CLI framework authority,
  entrypoint tests, help contracts, and runtime behavior checks all agree.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/quality/bom.py`

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/quality/test_bom_cyclopts_entrypoint.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`

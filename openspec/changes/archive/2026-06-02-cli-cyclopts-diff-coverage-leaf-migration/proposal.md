# Proposal: CLI Cyclopts Diff Coverage Leaf Migration

---

## Why

The CLI framework policy keeps Typer as the active global framework while Cyclopts is proven through
bounded public leaf-command pilots. `repo.check.quality.diff-coverage` is a small quality-gate leaf
with typed option parsing and no command-tree ownership, so it is a useful next pilot for proving
that Cyclopts can preserve option behavior without changing quality-policy semantics.

This change migrates only the diff-coverage check command binding to Cyclopts while preserving the
diff parsing, coverage JSON loading, threshold, and reporting behavior.

## What Changes

In scope:

- Convert `repo.check.quality.diff-coverage` to a Cyclopts app binding.
- Preserve `--coverage-json`, `--base`, `--head`, `--fail-under`, and `--show-missing`.
- Register the command-plane tool id as `cyclopts_app`.
- Add the tool id to the tracked Cyclopts pilot authority.
- Add focused Cyclopts entrypoint, registry, config, and framework tests for the migrated command.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Migrating the remaining quality checks in the same batch.
- Changing diff parsing, coverage JSON interpretation, threshold semantics, or report rendering.
- Changing root command-plane composition.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=Cyclopts pilot leaf command
  bindings can cover the quality diff-coverage check when registry declarations, CLI framework
  authority, entrypoint tests, help contracts, and runtime behavior checks all agree.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/quality/diff_coverage.py
    ```

- Tests:

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/cli/quality/test_diff_coverage_cyclopts_entrypoint.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`

# Proposal: CLI Cyclopts Module Layout Normalizer Leaf Migration

---

## Why

The CLI framework policy keeps Typer as the active global framework while Cyclopts is proven through
bounded public leaf-command pilots. The module-layout checker has already moved to Cyclopts, but the
paired `repo normalize module-layout` command still uses Typer. That leaves one semantic family
split across two parser frameworks and keeps a frequently used normalization command outside the
active pilot proof path.

This change migrates only the module-layout normalizer command binding to Cyclopts while preserving
the existing normalization owner, target resolution, changed-scope default, full-apply drift guard,
reporting behavior, and command-plane invocation shape.

## What Changes

In scope:

- Convert `repo.normalize.module-layout` to a Cyclopts app binding.
- Preserve optional positional path arguments.
- Preserve `--apply`, `--changed-only`, `--all`, `--base`, `--head`, `--rebuild`, and
  `--allow-large-migration`.
- Preserve command-plane config and JSON log options.
- Register the command-plane tool id as `cyclopts_app`.
- Add the tool id to the tracked Cyclopts pilot authority.
- Add focused Cyclopts entrypoint, registry, framework, help, and runtime behavior tests.
- Execute the actual command in changed-scope and explicit-path forms.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Changing module-layout schema, section ordering, normalization output, drift-budget policy, or
  target resolution semantics.
- Changing root command-plane composition.
- Migrating unrelated Typer commands.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=Cyclopts pilot leaf command
  bindings can cover the module-layout normalizer when registry declarations, CLI framework
  authority, entrypoint tests, help contracts, behavior checks, and runtime command execution all
  agree.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/normalization/cli.py
    ```

- Tests:

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/module/test_normalization_cli_cyclopts_entrypoint.py
    ```

  - `tests/unit/di_effect_tooling/repo/module/test_normalization_cli.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`

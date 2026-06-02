# Proposal: CLI Cyclopts Worktree Safety Leaf Migration

---

## Why

The CLI framework policy keeps Typer as the active global framework while Cyclopts is proven through
bounded public leaf-command pilots. The worktree safety checks are central to the repository's
single-writer and task-worktree governance loop, but their public command-plane leaves still used
Typer-era app bindings.

This change migrates the `repo check worktree` safety family to Cyclopts pilot leaf bindings while
preserving primary-checkout, primary-mutation, and single-writer behavior.

## What Changes

In scope:

- Convert `repo.check.worktree.primary-branch` to a Cyclopts app binding while preserving `--repair`
  and `--expected-branch`.
- Convert `repo.check.worktree.primary-mutation` to a Cyclopts app binding while preserving its
  read-only commit-isolation behavior.
- Convert `repo.check.worktree.single-writer` to a Cyclopts app binding while preserving local
  writer-lease conflict detection.
- Register all three command-plane tool ids as `cyclopts_app`.
- Add all three tool ids to the tracked Cyclopts pilot authority.
- Add focused Cyclopts entrypoint, registry, config, and framework tests for the migrated family.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Migrating root command-plane composition.
- Changing worktree safety policy semantics.
- Changing task-worktree creation, closeout, or repair behavior.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=Cyclopts pilot leaf command
  bindings can cover the worktree safety check family when registry declarations, CLI framework
  authority, entrypoint tests, and runtime behavior checks all agree.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/worktree/primary_branch.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/worktree/primary_mutation.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/worktree/single_writer.py
    ```

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/worktree/test_cyclopts_entrypoints.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/worktree/test_single_writer.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`

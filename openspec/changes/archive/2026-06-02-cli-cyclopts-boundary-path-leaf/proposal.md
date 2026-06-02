# Proposal: CLI Cyclopts Boundary Path Leaf

---

## Why

The previous Cyclopts boundary batch migrated only no-argument root issue checks and explicitly left
`repo.check.boundaries.execution-surface-private-access` callable because it accepts `PATH ...`
positional arguments. Leaving that path-taking leaf behind keeps the bounded Cyclopts pilot
incomplete for the boundary cluster and delays proof that Cyclopts can preserve scoped root
issue-check behavior, not just no-argument leaves.

This batch migrates that one command and proves positional argument parity through the same
command-plane policy, registry, config, help, and focused callback contracts.

## What Changes

In scope:

- Migrate `repo.check.boundaries.execution-surface-private-access` to a Cyclopts app binding.
- Preserve the existing public command path and `PATH ...` positional scope behavior.
- Keep issue collection in the existing execution-surface private-access collector.
- Declare the command id in the bounded Cyclopts pilot set.
- Update the command registry, CLI framework policy proof, config wiring proof, root issue-check
  contract expectations, Cyclopts pilot tests, and help-contract lock.

Out of scope:

- Global Typer replacement.
- Migrating unrelated callable root issue checks.
- Changing execution-surface private-access scanning rules or allowlists.
- Changing Python runtime floor, dependency posture, or CI layout.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-boundary-path-leaf; reuse=extend;
  change=`repo.check.boundaries.execution-surface-private-access` joins the bounded Cyclopts pilot
  with positional `PATH ...` parity and synchronized policy, registry, help, smoke, and focused test
  evidence; facet:surface=cli; facet:lifecycle=validation

## Impact

- Policy:

  - `.config/tooling/repo/cli_framework.toml`

- Registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Command module:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/execution/surface_private_access.py
    ```

- Tests and locks:

  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/contracts/test_root_issue.py`
  - `resources/locks/cli-help-contract.lock.json`

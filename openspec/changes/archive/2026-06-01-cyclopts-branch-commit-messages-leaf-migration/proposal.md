# Proposal: Cyclopts Branch Commit Messages Leaf Migration

---

## Why

Cyclopts migration needs to keep moving through bounded, proven leaf commands instead of remaining
an open discussion item. `di-effect repo branch commit-messages` is a branch-governance validation
leaf with no repository mutation surface; migrating it expands the pilot across commit-subject
policy while preserving the same public command path and command-plane proof gates.

## What Changes

In scope:

- Migrate `di-effect repo branch commit-messages` from Typer to the existing Cyclopts app runtime.
- Declare `repo.branch.commit-messages` in the bounded Cyclopts pilot command set.
- Preserve config/env precedence for the retained `--range` option through the governed Cyclopts
  prepared-callback helper.
- Update command-plane registry, CLI framework tests, command help tests, and the help contract
  lock.

Out of scope:

- Global Typer replacement.
- Removing Cyclopts benchmark or completion parity gates.
- Migrating mutating branch commands such as `repo.branch.fast-forward`.
- Changing Conventional Commit policy semantics or branch promotion policy.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-expansion; reuse=extend; change=the bounded
  Cyclopts pilot now includes the read-only branch commit-message validation command, with registry,
  policy, config precedence, help, smoke, and focused test proof; facet:surface=cli;
  facet:lifecycle=validation

## Impact

- Policy:

  - `.config/tooling/repo/cli_framework.toml`

- Registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Command module:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/commit_messages.py
    ```

- Tests and locks:

  - `tests/unit/di_effect_tooling/repo/branch_promotion/cli/test_commit_messages.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`
  - `resources/locks/cli-help-contract.lock.json`

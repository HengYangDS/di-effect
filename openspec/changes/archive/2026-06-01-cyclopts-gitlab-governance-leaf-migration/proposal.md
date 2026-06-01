# Proposal: Cyclopts GitLab Governance Leaf Migration

---

## Why

Cyclopts must move past repeated discussion and keep advancing through bounded, proven leaf command
migrations. `di-effect repo branch gitlab-governance` is the next useful branch-governance leaf: it
is read-only, keeps the same public command path, and exercises a richer option surface than the
previous branch audit command through retained GitLab observation payloads and closeout strictness.

## What Changes

In scope:

- Migrate `di-effect repo branch gitlab-governance` from Typer to the existing Cyclopts app runtime.
- Declare `repo.branch.gitlab-governance` in the bounded Cyclopts pilot command set.
- Preserve config/env precedence for `--project-json`, `--protected-branches-json`,
  `--commit-signature-json`, and `--require-remote-observation`.
- Update command-plane registry, CLI framework tests, command help tests, and the help contract
  lock.

Out of scope:

- Global Typer replacement.
- Removing Cyclopts benchmark or completion parity gates.
- Migrating mutating branch commands such as `repo.branch.fast-forward`.
- GitLab project metadata or branch-protection policy changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-expansion; reuse=extend; change=the bounded
  Cyclopts pilot now includes the read-only GitLab branch-governance contract command, with
  registry, policy, config precedence, help, smoke, and test proof; facet:surface=cli;
  facet:lifecycle=validation

## Impact

- Policy:

  - `.config/tooling/repo/cli_framework.toml`

- Registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Command module:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/gitlab_governance.py
    ```

- Tests and locks:

  - `tests/unit/di_effect_tooling/repo/branch_promotion/cli/test_gitlab_governance.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_registry_catalog.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`
  - `resources/locks/cli-help-contract.lock.json`

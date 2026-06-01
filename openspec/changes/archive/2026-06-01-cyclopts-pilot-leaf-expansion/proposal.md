# Proposal: Cyclopts Pilot Leaf Expansion

---

## Why

The repository already has a Cyclopts pilot runtime and one Cyclopts-backed command-plane entry:
`repo.branch.promotion-policy`. That proves the adapter can exist, but it does not yet prove the
migration process can advance beyond the initial pilot without relying on memory.

The next closure step is a small, real leaf migration under the existing command-plane registry,
plus policy, help-lock, smoke, and OpenSpec proof that the bounded pilot set remains explicit.

## What Changes

In scope:

- Migrate one low-risk branch-governance leaf command from Typer to Cyclopts while keeping it under
  the public `di-effect` command plane.
- Declare the migrated command in the CLI framework pilot command set.
- Preserve governed CLI config/env precedence for the migrated Cyclopts command through a shared
  prepared-callback helper.
- Update focused tests so the command-plane registry, CLI framework policy, and pilot binding check
  all agree.
- Extend CLI config wiring policy so Cyclopts commands with config options cannot silently expose
  inert `--config` surfaces.
- Refresh the CLI help semantic lock for the intentional Cyclopts help surface change.

Out of scope:

- Global Typer replacement.
- Benchmark-gate removal for Cyclopts as the global candidate.
- Command-plane root framework changes.
- Pydantic optionality or package upgrade decisions.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-expansion; reuse=extend; change=bounded Cyclopts
  leaf pilots can expand only when the policy pilot list, command-plane registry binding, CLI help
  contract lock, and CLI smoke proof all agree; facet:surface=cli; facet:lifecycle=validation

## Impact

- Affected policy:

  - `.config/tooling/repo/cli_framework.toml`
  - `.config/tooling/repo/cli_config.toml`

- Affected command-plane registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Affected command module:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance/gitlab/cli/branch_admin.py
    ```

- Affected runtime helper:

  - `packages/di-effect-tooling/src/di_effect_tooling/cli/runtime_support/frameworks/cyclopts.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/cli/runtime_support/config.py`

- Affected tests and locks:

  - `tests/unit/di_effect_tooling/test_cyclopts_runtime.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/governance/gitlab/cli/test_branch_admin.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_registry_catalog.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`
  - `resources/locks/cli-help-contract.lock.json`

# Proposal: Cyclopts Leaf Command Migration Next

---

## Why

Cyclopts is already a bounded leaf-command pilot, but two migrated leaves are still too little to
prove the migration path can keep advancing without global replacement or operator memory. The next
useful step is a real adjacent command migration inside the same branch-governance cluster, with
policy, registry, config precedence, help, smoke, and OpenSpec evidence all agreeing.

## What Changes

In scope:

- Migrate `di-effect repo branch audit-forbidden-remote` from Typer to the existing Cyclopts app
  runtime.
- Declare the migrated command in the bounded Cyclopts pilot command set.
- Preserve config/env precedence for `--output-json-path`, `--remote-name`, and `--strict`.
- Update command-plane registry and policy tests so undeclared Cyclopts spread remains blocked.
- Refresh the CLI help contract lock for the intentional public help semantic change.

Out of scope:

- Global Typer replacement.
- Removal of the benchmark gate for Cyclopts as the global candidate.
- Migrating mutating branch commands such as `repo.branch.fast-forward`.
- Dependency or Python runtime policy changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-expansion; reuse=extend; change=a third
  branch-governance leaf command can join the bounded Cyclopts pilot only through synchronized
  policy, registry, config, help, smoke, and test evidence; facet:surface=cli;
  facet:lifecycle=validation

## Impact

- Policy:

  - `.config/tooling/repo/cli_framework.toml`

- Registry:

  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/branch_workflows.json
    ```

- Command module:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/audit_forbidden_remote_branches.py
    ```

- Tests and locks:

  - `tests/unit/di_effect_tooling/repo/branch_promotion/cli/test_audit_forbidden_remote_branches.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_registry_catalog.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `resources/locks/cli-help-contract.lock.json`

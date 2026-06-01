# Proposal: CLI Cyclopts Command Surface Leaf Migration

---

## Why

`repo.check.policy.entrypoint-bootstrap` and `repo.check.policy.tool-shells` are small
command-surface governance checks that still expose `RootIssueCheck` callable command-plane
bindings. Their policy logic already lives below the command-surface check helpers; the remaining
gap is the public CLI framework binding.

Migrating these sibling leaves continues the bounded Cyclopts pilot through executable-surface
governance without changing bootstrap policy, tool-shell classification policy, or the command-plane
registry model.

## What Changes

In scope:

- Add `repo.check.policy.entrypoint-bootstrap` and `repo.check.policy.tool-shells` to the bounded
  Cyclopts pilot command set.
- Convert the two command-surface policy CLI modules to the governed Cyclopts app pattern.
- Preserve collector functions, issue wording, hint text, usage text, and read-only behavior.
- Update command registry, help contract, root help, and focused pilot tests.

Out of scope:

- Global Typer-to-Cyclopts replacement.
- Changing direct-run bootstrap policy or tool-shell classification policy.
- Migrating broader policy, boundary, import, or layout checks.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-command-surface-leaves; reuse=extend; change=the bounded
  Cyclopts pilot may include the read-only `repo.check.policy.entrypoint-bootstrap` and
  `repo.check.policy.tool-shells` policy commands, and proof gates must preserve registry binding,
  help output, config/log-json controls, collector delegation, issue rendering, and hint text;
  facet:surface=cli; facet:lifecycle=validation

## Impact

- CLI policy and registry:

  - `.config/tooling/repo/cli_framework.toml`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `resources/locks/cli-help-contract.lock.json`

- Runtime implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/command_surfaces/entrypoint_bootstrap.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/command_surfaces/tool_shells.py
    ```

- Tests:

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/cli/command_surfaces/test_entrypoint_bootstrap.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/command_surfaces/test_tool_shells.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`

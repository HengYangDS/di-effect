# Proposal: CLI Cyclopts Artifact Defaults Leaf Migration

---

## Why

The Cyclopts pilot now covers branch governance and changed-scope projection, but it still needs a
small policy-check leaf to prove the migration pattern works for repository checks that use the
shared `--config`, `--config-section`, and `--log-json` controls without command-specific domain
options.

`repo.check.artifacts.defaults` is a low-risk candidate: it is read-only, policy-owned, covered by
focused target-scanning tests, and runs in normal policy gates.

## What Changes

In scope:

- Add `repo.check.artifacts.defaults` to the bounded Cyclopts pilot command set.
- Convert `di_effect_tooling.repo.policy.checks.cli.artifacts.defaults` from the prepared Typer
  entrypoint helper to a Cyclopts app.
- Preserve the command's read-only behavior and shared config/log-json option surface.
- Update command registry, help contract, and focused pilot tests.

Out of scope:

- Global Typer-to-Cyclopts replacement.
- Migrating mutating artifact, worktree, or branch commands.
- Changing artifact-default policy semantics.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-artifact-defaults-policy-leaf; reuse=extend; change=the
  bounded Cyclopts pilot may include the read-only `repo.check.artifacts.defaults` policy-check
  command, and command-plane proof gates must preserve registry binding, help output,
  config/log-json controls, and policy behavior; facet:surface=cli; facet:lifecycle=validation

## Impact

- CLI policy and registry:

  - `.config/tooling/repo/cli_framework.toml`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `resources/locks/cli-help-contract.lock.json`

- Runtime implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts/defaults.py`

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/artifacts/test_defaults.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`

# Proposal: CLI Cyclopts Dependency Floor Leaf Migration

---

## Why

`repo.check.dependencies.floor` is the remaining simple dependency-governance leaf still using the
prepared Typer command helper. It is read-only, has no command-specific options beyond the shared
config/log-json controls, and checks a bounded requirements-file surface.

Migrating this leaf continues the Cyclopts pilot through dependency governance without changing the
dependency floor policy or broadening into package mutation.

## What Changes

In scope:

- Add `repo.check.dependencies.floor` to the bounded Cyclopts pilot command set.
- Convert `di_effect_tooling.repo.policy.checks.cli.dependencies.floor` from the prepared Typer
  entrypoint helper to a Cyclopts app.
- Preserve requirements-file discovery, lock-file exclusion, invalid requirement reporting, missing
  minimum-version reporting, skip behavior, and structured output.
- Update command registry, help contract, root help, and focused pilot tests.

Out of scope:

- Global Typer-to-Cyclopts replacement.
- Changing dependency floor semantics.
- Migrating optional dependency usage or mutating package metadata commands.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-dependency-floor-leaf; reuse=extend; change=the bounded
  Cyclopts pilot may include the read-only `repo.check.dependencies.floor` policy command, and proof
  gates must preserve registry binding, help output, config/log-json controls, requirements-file
  discovery, lock-file exclusion, skip behavior, and structured dependency-floor reports;
  facet:surface=cli; facet:lifecycle=validation

## Impact

- CLI policy and registry:

  - `.config/tooling/repo/cli_framework.toml`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `resources/locks/cli-help-contract.lock.json`

- Runtime implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/floor.py`

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/dependencies/test_floor.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`

# Proposal: CLI Cyclopts Dependency Consistency Leaf Migration

---

## Why

The Cyclopts pilot has moved through branch governance, changed-scope projection, artifact policy,
and CLI config self-check surfaces. The next useful leaf is `repo.check.dependencies.consistency`
because it is read-only, package-metadata owned, and dependency-governance relevant without being a
mutating command.

Migrating this leaf keeps the Cyclopts work tied to real command-plane behavior while preserving the
existing dependency consistency checker as the semantic owner.

## What Changes

In scope:

- Add `repo.check.dependencies.consistency` to the bounded Cyclopts pilot command set.
- Convert `di_effect_tooling.repo.policy.checks.cli.dependencies.consistency` from the prepared
  Typer entrypoint helper to a Cyclopts app.
- Preserve package metadata scanning, version conflict detection, marker mismatch detection, invalid
  requirement handling, missing minimum-version reporting, and structured output.
- Update command registry, help contract, root help, and focused pilot tests.

Out of scope:

- Global Typer-to-Cyclopts replacement.
- Changing dependency policy semantics.
- Migrating mutating dependency commands or package metadata sync commands.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-dependency-consistency-leaf; reuse=extend; change=the
  bounded Cyclopts pilot may include the read-only `repo.check.dependencies.consistency` policy
  command, and proof gates must preserve registry binding, help output, config/log-json controls,
  package metadata validation behavior, and structured dependency-consistency reports;
  facet:surface=cli; facet:lifecycle=validation

## Impact

- CLI policy and registry:

  - `.config/tooling/repo/cli_framework.toml`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `resources/locks/cli-help-contract.lock.json`

- Runtime implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/consistency.py
    ```

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/dependencies/test_consistency.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`

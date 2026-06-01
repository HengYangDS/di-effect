# Proposal: CLI Cyclopts Dependency Lock Markers Leaf Migration

---

## Why

`repo.check.dependencies.lock-markers` is a small dependency-governance check that still exposes a
`RootIssueCheck` callable command-plane binding. It scans tracked requirements lock files for
platform-specific packages and reports missing or incorrect platform markers.

Migrating this leaf continues the bounded Cyclopts pilot through dependency governance without
changing lock-marker policy or broadening into package metadata mutation.

## What Changes

In scope:

- Add `repo.check.dependencies.lock-markers` to the bounded Cyclopts pilot command set.
- Convert `di_effect_tooling.repo.policy.checks.cli.dependencies.lock_markers` to the governed
  Cyclopts app pattern.
- Preserve lock-file discovery, platform-specific package marker validation, issue wording, hint,
  usage text, and success/failure behavior.
- Update command registry, help contract, root help, and focused pilot tests.

Out of scope:

- Global Typer-to-Cyclopts replacement.
- Changing platform-marker policy or lock-file ownership.
- Migrating assembly-contract or module-contract dependency checks.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-dependency-lock-markers-leaf; reuse=extend; change=the
  bounded Cyclopts pilot may include the read-only `repo.check.dependencies.lock-markers` policy
  command, and proof gates must preserve registry binding, help output, config/log-json controls,
  lock-file discovery, platform-marker validation, issue rendering, and hint text;
  facet:surface=cli; facet:lifecycle=validation

## Impact

- CLI policy and registry:

  - `.config/tooling/repo/cli_framework.toml`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `resources/locks/cli-help-contract.lock.json`

- Runtime implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/lock_markers.py
    ```

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/dependencies/test_lock_markers.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`

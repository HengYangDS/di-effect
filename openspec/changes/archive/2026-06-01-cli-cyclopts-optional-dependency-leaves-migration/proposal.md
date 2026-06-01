# Proposal: CLI Cyclopts Optional Dependency Leaves Migration

---

## Why

The bounded Cyclopts pilot already covers dependency consistency, dependency floor, and dependency
lock-marker policy leaves. The optional dependency checks remain split across older command helper
patterns even though they are the proof tools that keep Pydantic optionality bounded.

Migrating `repo.check.dependencies.optional-extras` and `repo.check.dependencies.optional-usage`
continues the dependency-governance slice without changing optional dependency policy, Pydantic
optionality, or the global Typer framework decision.

## What Changes

In scope:

- Add `repo.check.dependencies.optional-extras` and `repo.check.dependencies.optional-usage` to the
  bounded Cyclopts pilot command set.
- Convert both optional dependency check leaves to the governed Cyclopts app pattern.
- Preserve optional group MECE validation, `all` extra alignment, optional usage scanning, mismatch
  rendering, hint text, and success/failure behavior.
- Update command registry, help contract, root help, CLI config, and pilot registration proofs.

Out of scope:

- Global Typer-to-Cyclopts replacement.
- Promoting Pydantic from optional to mandatory.
- Changing optional dependency source hints, package metadata semantics, or requirement group
  policy.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-optional-dependency-leaves; reuse=extend; change=the bounded
  Cyclopts pilot may include the read-only `repo.check.dependencies.optional-extras` and
  `repo.check.dependencies.optional-usage` policy commands, and proof gates must preserve registry
  binding, help output, config/log-json controls, optional group validation, optional usage
  scanning, issue rendering, and hint text; facet:surface=cli; facet:lifecycle=validation

## Impact

- CLI policy and registry:

  - `.config/tooling/repo/cli_framework.toml`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `resources/locks/cli-help-contract.lock.json`

- Runtime implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/optional/extras.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/optional/usage.py
    ```

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/dependencies/test_optional_extras.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/dependencies/test_optional_usage.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`

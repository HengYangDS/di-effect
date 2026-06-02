# Proposal: CLI Cyclopts Exception Budget Leaf Migration

---

## Why

The CLI framework policy keeps Typer as the active global framework while Cyclopts is proven through
bounded public leaf-command pilots. The governance policy family already includes Cyclopts pilot
bindings for policy registries, principle checks, public API registry, and residue-boundary checks.
`di-effect repo check governance exception-budget` still used a Typer app binding, leaving a
governance-policy enforcement command outside the active pilot proof set.

This change migrates the exception-budget governance check to a Cyclopts pilot leaf binding while
preserving its runtime behavior, command-plane identity, and exception-growth policy semantics.

## What Changes

In scope:

- Convert the exception-budget governance CLI module from a Typer app binding to a Cyclopts app
  binding.
- Preserve `--policy`, `--base`, `--head`, and `--allow-increase` option semantics.
- Preserve the public runtime `run(args)` API for direct policy and test callers.
- Register the command-plane tool id as `cyclopts_app`.
- Add the tool id to the tracked Cyclopts pilot authority.
- Add focused Cyclopts entrypoint and framework-contract tests for the migrated command.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Migrating root command-plane composition.
- Changing exception-budget policy semantics or approval requirements.
- Removing Typer from runtime requirements.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=Cyclopts governance-policy
  pilot leaf bindings include the exception-budget enforcement command when the command registry,
  CLI framework authority, entrypoint behavior tests, and runtime API parity all agree.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/budget/exception.py
    ```

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/policy/test_exception_budget.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`

# Proposal: CLI Framework Help Inventory Proof

---

## Why

The repository has already decided that Typer remains the active CLI framework and Cyclopts is only
a benchmark-gated replacement candidate. The weak point is that the migration prerequisites still
live mostly as prose in `.config/tooling/repo/cli_framework.toml`: command inventory parity,
help/completion/exit-code parity, and benchmark evidence are named, but the policy does not prove
which existing command-plane gates own those facts.

That leaves a regression path where a future edit can keep the right words while removing or
misnaming the actual proof commands. A framework migration should not start from remembered intent;
it should start from command-plane-registered checks that are present, executable, and attached to
the existing CLI inventory and runtime proof surfaces.

## What Changes

In scope:

- Add structured Cyclopts migration proof gates to `.config/tooling/repo/cli_framework.toml`.
- Validate that each structured gate references existing command-plane tool identifiers.
- Require gates for command inventory parity, help/exit-code smoke parity, shell-completion parity,
  and benchmark evidence.
- Compose the structured gate validation into both `repo check cli framework` and the existing CI
  runtime policy check.

Out of scope:

- Migrating Typer command implementations to Cyclopts.
- Adding a new CLI framework authority file.
- Reworking benchmark content or changing Python runtime lane policy.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-migration-proof; reuse=extend; change=runtime readiness
  must prove Cyclopts migration prerequisites from structured CLI framework policy gates bound to
  registered command-plane checks.

## Impact

- Affected code/tests:

  - `.config/tooling/repo/cli_framework.toml`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/cli/_framework/policy.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/cli/framework.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/config/ci_runtime_policy.py
    ```

  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`

- Operational risk:

  - The CLI framework check becomes stricter when `cli_framework.toml` changes. If a proof command
    is renamed, the policy must be updated with the registry change in the same batch.

# Proposal: CLI Framework Cyclopts Self-Check

---

## Why

The CLI framework policy already treats Cyclopts as a bounded leaf-command pilot while Typer remains
the active root framework. Several proof and policy leaves have been migrated, but
`repo.check.cli.framework` still used the older callable parser path even though it is the command
that validates Cyclopts pilot authority, registry binding, and migration proof gates.

That leaves the framework governance loop slightly asymmetric: the CLI framework self-check can
validate Cyclopts leaves without proving that its own command-plane binding uses the same governed
Cyclopts helper contract. This change closes that gap with one narrow, read-only leaf migration.

## What Changes

In scope:

- Convert `di_effect_tooling.repo.policy.checks.cli.interface.framework` to a Cyclopts app.
- Preserve the existing CLI framework inspection, fingerprint, cache, report, and proof-gate logic.
- Preserve `--root` and repeated `--path` inputs.
- Preserve command-plane `--config`, `--config-section`, and `--log-json` controls through the
  governed Cyclopts prepared-callback helper.
- Change the command registry binding for `repo.check.cli.framework` to `kind = "cyclopts_app"`.
- Add `repo.check.cli.framework` to the bounded Cyclopts pilot command set.
- Update policy-loader, framework-check, config-wiring, and command-registry tests.
- Regenerate the CLI help contract if the public help semantics intentionally change.

Out of scope:

- Global Typer-to-Cyclopts replacement.
- Migrating mutating commands or root command groups.
- Changing CLI framework policy semantics, migration proof-gate semantics, or command inventory
  ownership.
- Changing unrelated Cyclopts pilot commands.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-cli-framework-selfcheck-leaf; reuse=extend; change=the
  bounded Cyclopts pilot may include the read-only `repo.check.cli.framework` self-check command,
  and proof gates must preserve command registry binding, config/log-json controls, repeated path
  inputs, help contract parity, and smoke behavior; facet:surface=cli; facet:lifecycle=validation

## Impact

- CLI policy and registry:

  - `.config/tooling/repo/cli_framework.toml`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `resources/locks/cli-help-contract.lock.json`

- Runtime implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/interface/framework.py`

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_registry_catalog.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`

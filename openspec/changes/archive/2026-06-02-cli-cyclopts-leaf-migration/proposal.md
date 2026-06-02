# Proposal: CLI Cyclopts Leaf Migration

---

## Why

The CLI framework policy already declares Cyclopts as an active leaf-command pilot, but the
remaining migration posture must advance through real command bindings, not prose. A safe next slice
is one OpenSpec tooling leaf command with bounded options, existing runtime tests, and public
command registry coverage.

This change migrates `di-effect repo openspec check toolchain-probe` from the default Typer app
binding to the Cyclopts pilot binding while preserving the public runtime function and command
behavior.

## What Changes

In scope:

- Convert `di_effect_tooling.openspec.cli.toolchain_probe` from Typer app binding to Cyclopts app
  binding.
- Preserve the public `run(args)` runtime API used by focused tests and callers.
- Preserve `--continue-on-failure` / `--fail-fast`, `--report-json`, `--command-timeout-seconds`,
  `--config`, `--config-section`, and `--log-json` semantics.
- Register `repo.openspec.check.toolchain-probe` as a `cyclopts_app` command-plane binding.
- Add the command to the tracked Cyclopts pilot tool id list.
- Add focused CLI parity evidence for the migrated entrypoint.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Migrating root command-plane composition.
- Migrating commands with passthrough argv tails or shell completion edge cases.
- Removing Typer from runtime requirements.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=Cyclopts pilot leaf command
  bindings must be declared in the CLI framework authority, registered as `cyclopts_app`, and backed
  by command behavior parity evidence.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/toolchain_probe.py`

- Tests:

  - `tests/unit/di_effect_tooling/openspec/cli/test_toolchain_probe.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`

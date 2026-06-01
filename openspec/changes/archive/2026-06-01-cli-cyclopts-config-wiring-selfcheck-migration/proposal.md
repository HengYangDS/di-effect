# Proposal: CLI Cyclopts Config Wiring Selfcheck Migration

---

## Why

The Cyclopts pilot now covers branch governance, changed-scope projection, and artifact policy
checks. The next higher-value leaf is the CLI config wiring self-check because it validates the same
`--config`, `--config-section`, and `--log-json` contract that migrated Cyclopts commands must use.

`repo.check.cli.config` is read-only and cache-backed. Migrating it proves that a command-plane
self-check can use the governed Cyclopts callback helper while still rejecting migrated commands
that bypass that helper.

## What Changes

In scope:

- Add `repo.check.cli.config` to the bounded Cyclopts pilot command set.
- Convert `di_effect_tooling.repo.policy.checks.cli.interface.config` from the prepared Typer
  entrypoint helper to a Cyclopts app.
- Preserve fingerprint/cache-backed issue reporting for CLI config wiring findings.
- Update command registry, help contract, root help, and focused pilot tests.

Out of scope:

- Global Typer-to-Cyclopts replacement.
- Changing CLI config wiring inspection semantics.
- Migrating mutating commands or root command groups.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-cli-config-selfcheck-leaf; reuse=extend; change=the bounded
  Cyclopts pilot may include the read-only `repo.check.cli.config` self-check command, and proof
  gates must preserve registry binding, help output, config/log-json controls, fingerprint/cache
  behavior, and the checker's ability to reject Cyclopts config-helper bypasses; facet:surface=cli;
  facet:lifecycle=validation

## Impact

- CLI policy and registry:

  - `.config/tooling/repo/cli_framework.toml`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `resources/locks/cli-help-contract.lock.json`

- Runtime implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/interface/config.py`

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`

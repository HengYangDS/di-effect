# Proposal: CLI Framework Inventory Parity Proof

---

## Why

The repository correctly keeps Typer as the active CLI framework and Cyclopts as a
benchmark-required candidate, but the migration proof still had one prose-shaped gap: help text and
exit-code parity were represented by the broad CLI smoke gate only. Smoke catches broken commands,
but it does not leave a tracked semantic contract that a future framework adapter can compare before
or after migration.

This change turns public CLI help semantics into a governed lock file and command-plane check. The
lock is not a second CLI authority; it is a reproducible projection from the command-plane registry
and current command help output.

## What Changes

In scope:

- Add `di-effect repo check cli help-contract` to build or verify a tracked public CLI help lock.
- Register the check in the command-plane registry and baseline policy catalog.
- Bind the new check to the existing CLI framework migration proof gate in
  `.config/tooling/repo/cli_framework.toml`.
- Allow the JSON lock through the existing format-selection policy.
- Add focused tests for help semantic extraction, contract diffing, policy wiring, and migration
  proof gate ownership.

Out of scope:

- Migrating Typer commands to Cyclopts.
- Adding a new CLI framework authority.
- Snapshotting full help prose or terminal formatting.
- Replacing CLI smoke or completion checks.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-help-contract-proof; reuse=extend; change=CLI framework
  migration proof gates require a tracked public help contract lock in addition to smoke,
  completion, and benchmark evidence; facet:surface=cli; facet:lifecycle=validation

## Impact

- Affected policy:

  - `.config/tooling/repo/cli_framework.toml`
  - `.config/tooling/repo/format_selection.toml`

- Affected command surfaces:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `di-effect repo check cli help-contract`

- Affected proof artifacts:

  - `resources/locks/cli-help-contract.lock.json`

- Affected tests:

  - CLI framework policy tests
  - CLI help contract tests
  - policy catalog/static command tests

# Proposal: CLI Cyclopts OpenSpec Artifact Paths Leaf

---

## Why

The Cyclopts pilot set is already active for many read-only policy leaves, but
`repo.openspec.check.artifact-paths` still uses the Typer adapter even though it is a narrow
cache-backed OpenSpec gate. Migrating it extends the pilot through a real command-plane leaf instead
of stopping after the previous JSON rendering migration.

## What Changes

- Migrate `repo.openspec.check.artifact-paths` from Typer to a Cyclopts leaf app.
- Keep existing OpenSpec artifact-path runtime behavior, cache behavior, and host-env reexec
  forwarding intact.
- Add the migrated command to the bounded Cyclopts pilot set.
- Update command-plane registry kind and focused tests for the migrated leaf.

## Non-Goals

- No global Typer replacement.
- No behavior change to artifact-path inspection rules or cache keys.
- No migration of multi-command OpenSpec workflows in this batch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-openspec-artifact-paths-leaf; reuse=extend; change=the
  OpenSpec artifact-path gate becomes a bounded Cyclopts pilot leaf and the pilot set remains
  registry-exact.

# Proposal: CLI Cyclopts OpenSpec Change Completeness Leaf

---

## Why

`repo.openspec.check.change-completeness` is a read-only OpenSpec lifecycle gate, but it still used
the Typer adapter while adjacent OpenSpec check leaves have moved into the bounded Cyclopts pilot.
Keeping this leaf on Typer prolongs parser split-brain in the same command family without adding
runtime safety.

## What Changes

- Migrate `repo.openspec.check.change-completeness` from Typer to a Cyclopts leaf app.
- Preserve active-change completeness checks, workspace consistency checks, routing governance
  findings, warning/error reports, and host-env reexec forwarding.
- Add the migrated command to the bounded Cyclopts pilot set.
- Update command-plane registry kind, help lock, and focused tests for the migrated leaf.

## Non-Goals

- No global Typer replacement.
- No behavior change to OpenSpec change-completeness validation rules.
- No migration of `live-spec-diff` or `spec-deltas` in this batch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-openspec-change-completeness-leaf; reuse=extend; change=the
  OpenSpec change-completeness gate becomes a bounded Cyclopts pilot leaf and the pilot set remains
  registry-exact.

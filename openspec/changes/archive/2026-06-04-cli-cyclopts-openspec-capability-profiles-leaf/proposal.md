# Proposal: CLI Cyclopts OpenSpec Capability Profiles Leaf

---

## Why

The Cyclopts pilot has moved several read-only policy leaves and one OpenSpec gate, but
`repo.openspec.check.capability-profiles` still used the Typer adapter. That left adjacent OpenSpec
checks split across parser frameworks even though capability-profile validation is also a narrow
read-only leaf with existing runtime ownership.

## What Changes

- Migrate `repo.openspec.check.capability-profiles` from Typer to a Cyclopts leaf app.
- Preserve capability-profile loading, live capability catalog validation, host-env reexec
  forwarding, and existing report behavior.
- Add the migrated command to the bounded Cyclopts pilot set.
- Update command-plane registry kind and focused tests for the migrated leaf.

## Non-Goals

- No global Typer replacement.
- No behavior change to capability-profile validation rules.
- No migration of multi-command OpenSpec workflows in this batch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-openspec-capability-profiles-leaf; reuse=extend; change=the
  OpenSpec capability-profile gate becomes a bounded Cyclopts pilot leaf and the pilot set remains
  registry-exact.

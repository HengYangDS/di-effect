# Proposal: CLI Cyclopts OpenSpec Diff Delta Leaves

---

## Why

The OpenSpec check family now has several Cyclopts pilot leaves, but `live-spec-diff` and
`spec-deltas` still use the Typer adapter. Leaving these two final diff/delta guards behind keeps
the same OpenSpec check family split across parser frameworks and leaves pilot closure dependent on
operator memory.

## What Changes

- Migrate `repo.openspec.check.live-spec-diff` from Typer to a Cyclopts leaf app.
- Migrate `repo.openspec.check.spec-deltas` from Typer to a Cyclopts leaf app.
- Preserve live-spec scope checks, explicit removal or rename detection, spec-delta changed-surface
  aggregation, report behavior, and host-env reexec forwarding.
- Add both migrated commands to the bounded Cyclopts pilot set.
- Update command-plane registry kinds, help lock, and focused tests for both migrated leaves.

## Non-Goals

- No global Typer replacement.
- No behavior change to live-spec-diff or spec-delta validation rules.
- No migration of multi-command OpenSpec workflows in this batch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-openspec-diff-delta-leaves; reuse=extend; change=the
  remaining OpenSpec diff/delta check gates become bounded Cyclopts pilot leaves and the pilot set
  remains registry-exact.

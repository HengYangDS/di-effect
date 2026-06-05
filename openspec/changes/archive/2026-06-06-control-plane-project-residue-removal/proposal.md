# Proposal: control-plane-project-residue-removal

## Summary

Remove the retired `di-effect control-plane project` failure shell and keep provider projection on
the registered `di-effect repo workflow projection` command-plane surface.

## Problem

The active coordination spec still described `di-effect control-plane project` as a dry-run-first
authority projection command, but the implementation no longer projected anything. It only returned
a structured failure saying the legacy `work_tracking.sync` runtime had been removed.

That left a historical command surface in the live CLI and made the spec contradict the executable
system. The current projection runtime already exists under the command-plane registry as
`di-effect repo workflow projection`.

## Scope

- Delete the `control-plane project` CLI wiring and retired failure-only implementation.
- Update the live control-plane coordination spec to point provider projection at
  `di-effect repo workflow projection`.
- Add a residue-boundary guard so the retired failure shell and reason token cannot return.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=provider-projection-surface; reuse=replace; change=provider
  projection uses the registered repo workflow command-plane surface, not the removed local
  control-plane failure shell.

## Non-Goals

- Removing the active work-tracking projection runtime.
- Changing GitLab provider semantics.
- Replacing local-first control-plane task mutation behavior.

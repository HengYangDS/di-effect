# Tasks: Resolve control-plane worktree root from the current checkout

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-03-29

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the control-plane root currently resolves to the canonical installed checkout
  instead of the active isolated worktree checkout.
- [x] 0.2 Route the normative delta to `control-plane-coordination`.

______________________________________________________________________

## Implementation

- [x] 1.1 Make control-plane path resolution prefer the current checkout root when the command
  runs inside a recognizable repo checkout.
- [x] 1.2 Preserve fallback to the canonical installed-package root when the current working
  directory is not a recognizable checkout, and align the shared repo-root helper with that rule.

______________________________________________________________________

## Validation

- [x] 2.1 Add regression coverage for nested checkout execution and non-checkout fallback across
  the shared repo-root helper and control-plane path surface.
- [x] 2.2 Run targeted Ruff and pytest validation for the touched control-plane files.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the fix lands and live specs are synchronized.

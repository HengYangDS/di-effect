# Tasks: Share primary worktree hook guards

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm `origin/dev` already contains the primary-worktree branch and mutation invariants,
  and scope this change to hook-entry reuse only.

______________________________________________________________________

## Implementation

- [x] 1.1 Add one shared hook helper for launching primary-worktree guard modules.
- [x] 1.2 Route `pre-commit` and `pre-push` through the shared hook helper.
- [x] 1.3 Update hook regression coverage for the shared runner path.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted hook unit validation.
- [x] 2.2 Run the fast policy lane with the OpenSpec delta in place.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the follow-up hook refactor is merged.

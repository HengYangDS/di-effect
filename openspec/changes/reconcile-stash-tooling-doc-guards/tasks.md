# Tasks: Reconcile Residual Stash Tooling and Docs Guards

## Status

- State: in-progress
- Progress: 3/4 completed
- Last Updated: 2026-03-26

## Change Preparation

- [x] 0.1 Confirm the residual stash scope and conflict boundaries.

## Implementation

- [ ] 1.1 Recover residual docs, config, script, and test changes from stash without
  dropping current `dev` content.
- [ ] 1.2 Preserve current `packages/` owners where the stash snapshot is older than
  the landed implementation.
- [ ] 1.3 Restore remaining stash-held example/doc artifacts that were deleted from the
  current tree but still need reconciliation review.
- [ ] 1.4 Normalize duplicate case-only Git paths so Windows worktrees expose one
  canonical lowercase surface.

## Validation

- [ ] 2.1 Run repository gates for the staged recovery set.
- [ ] 2.2 Update task state after the stash reconciliation commit lands.

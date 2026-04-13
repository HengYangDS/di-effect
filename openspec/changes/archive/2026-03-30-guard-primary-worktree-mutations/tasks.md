# Tasks: Guard primary worktree mutations

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-30

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the primary checkout is the shared `dev` coordination root and linked
  `task/*` worktrees are the only implementation workspaces.
- [x] 0.2 Route the fix to `control-plane-coordination` instead of inventing a second git or IDE
  workflow dialect.

______________________________________________________________________

## Implementation

- [x] 1.1 Add one local mutation check that rejects tracked staged
  commits from the primary checkout.
- [x] 1.2 Wire the mutation guard into the tracked pre-commit hook so direct git commits and
  agent-driven commit flows fail before commit creation.
- [x] 1.3 Update tracked agent entry surfaces to direct implementation work from the primary
  checkout into linked task worktrees.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit validation for the mutation check and pre-commit
  integration.
- [x] 2.2 Run the fast policy lane with the OpenSpec delta in place.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the guard is merged and promoted through `dev`.

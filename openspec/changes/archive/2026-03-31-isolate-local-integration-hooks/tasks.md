# Tasks: Isolate local integration plumbing from git hooks

______________________________________________________________________

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the local-first integration failure is caused by hook side effects during
  replay-time git plumbing rather than by branch divergence or a dirty baseline.

______________________________________________________________________

## Implementation

- [x] 1.1 Resolve concrete git directories for both primary checkouts and linked worktrees.
- [x] 1.2 Run integration replay and primary fast-forward plumbing with hook isolation while keeping
  ordinary commit and push hooks unchanged.
- [x] 1.3 Add regression coverage for linked-worktree `.git` indirection and hook-isolated command
  construction.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit coverage for the integration helper and CLI wrapper without repository
  coverage coupling.

______________________________________________________________________

## Closeout

- [x] 3.1 Re-run the real local integration CLI and archive the change after merge.

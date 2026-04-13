# Tasks: Bootstrap task worktree PyCharm entrypoint

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-03-30

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the primary checkout invariant is `dev` in the main checkout and task work belongs in linked `task/*` worktrees.
- [x] 0.2 Route the workflow and IDE bootstrap change to `control-plane-coordination` instead of inventing a separate IDE capability.
- [x] 0.3 Record the boundary between official OpenSpec lifecycle surfaces and repo-local task-worktree bootstrap helpers.

______________________________________________________________________

## Implementation

- [x] 1.1 Extend `scripts.git.create_task_worktree` with optional PyCharm bootstrap flags.
- [x] 1.2 Apply the tracked `.idea` template inside the created worktree when requested.
- [x] 1.3 Resolve and launch PyCharm for the created worktree with explicit override support and fail-closed errors.
- [x] 1.4 Update the IDE workflow guide so the primary checkout PyCharm window stays on `dev` and task work opens in separate worktree windows.
- [x] 1.5 Add regression coverage for optional IDE bootstrap actions and launcher resolution paths.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted compile and unit validation for the task-worktree bootstrap changes.
- [x] 2.2 Run the fast policy lane with the tracked OpenSpec delta in place and record the result.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the implementation is merged through `dev` and promoted to `master`.

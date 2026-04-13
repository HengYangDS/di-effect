# Design: Archive local task-branch refs

______________________________________________________________________

## Context

Automatic cleanup already protects `task/*` refs because the repository treats linked task
worktrees as the canonical implementation surface. The cleanup gap starts after that point: once a
task branch has been integrated or superseded, operators still need a durable local archive before
they can safely delete the ref.

The design should preserve the existing safety boundary. Automatic hooks should continue to leave
`task/*` refs alone, while one explicit command handles the narrower archival workflow.

______________________________________________________________________

## Decisions

1. Add one explicit manual archive surface instead of changing automatic cleanup.

   - The hook contract should remain conservative because it cannot distinguish active unpublished
     work from truly disposable refs.
   - A manual command keeps the deletion decision intentional and local-first.

1. Archive outside the repository under a sibling preservation root.

   - The archive must survive later branch deletion and repository churn.
   - The default root follows the established local preservation pattern:
     `preservation-<primary-repo>/branch-cleanup-<stamp>/`.

1. Verify bundles before deleting refs.

   - Each archived branch writes metadata (`branch-head`, primary-branch head, unique log, cherry,
     remote refs pointing at the same head) plus a `git bundle`.
   - `--delete` only removes the local refs after `git bundle verify` succeeds for every requested
     branch.

1. Reject worktree-bound task branches.

   - A branch checked out in any active worktree is still part of live implementation state.
   - The command should fail with the bound worktree path instead of rebinding or deleting that ref.

______________________________________________________________________

## Consequences

- Positive:

  - local cleanup becomes repeatable and recoverable
  - automatic cleanup semantics stay unchanged
  - branch-ref removal no longer depends on ad hoc shell sequences

- Negative:

  - operators still need to run an explicit command; old refs are not removed automatically
  - the archive root can accumulate bundles over time and may need occasional manual pruning

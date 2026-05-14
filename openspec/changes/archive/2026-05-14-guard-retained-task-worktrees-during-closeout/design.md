# Design: Guard retained task worktrees during closeout

---

## Decision

Use Git's native worktree lock as the retention authority for local task worktrees. The repository
already depends on `git worktree list --porcelain` as the coordination source for linked worktree
state. Extending that parser to carry `locked` metadata keeps the retention signal inside the same
local Git authority instead of adding a second registry.

## Classification

`TaskCloseoutAuditEntry` carries two new read-only fields:

- `worktree_locked`
- `worktree_lock_reason`

A linked task worktree that is active, locked, and landed in the primary branch is classified as
`retained_worktree`. This classification is neither an actionable closeout state nor a blocking
review state. It means the task's patch may already be integrated, while the worktree identity still
has local operational purpose.

Locked worktrees that are not landed remain manual review cases because the operator must decide
whether the lock is protecting active work, an unfinished handoff, or stale local state.

## Mutation Guard

The closeout runtime rejects retirement for locked task worktrees before it removes the linked
checkout or archives/deletes the local ref. This guard exists in both paths:

- explicit task closeout
- landed-task retirement

The rejection tells the operator to unlock before retirement and includes the lock reason when Git
provided one.

## Non-Goals

This change does not alter ordinary clean landed task retirement. It also does not define long-term
semantic ownership for retained worktrees beyond the local Git lock. If a retained worktree needs to
become active work in a follow-up task, that should be represented by the normal task execution and
handoff surfaces.

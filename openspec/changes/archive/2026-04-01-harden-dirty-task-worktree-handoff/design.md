# Design: Harden dirty task worktree handoff

______________________________________________________________________

## Context

The repository already has two adjacent mechanisms:

- `retire_task_worktree` can remove a landed task worktree, but only when it is clean
- `handoff_primary_dirty_worktree` can preserve dirty primary-checkout scope by moving it into a
  fresh task worktree

The missing middle is a dirty task-worktree equivalent. That gap matters because landed task
worktrees often only remain open due to a small amount of unfinished local scope, but current
tooling forces operators to preserve that scope manually before cleanup.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- preserve dirty task-worktree scope without discarding tracked or untracked changes
- allow optional cleanup and retirement of the source worktree after successful handoff
- reuse the existing dirty-scope capture/apply logic instead of inventing a parallel mechanism

**Non-Goals:**

- automatic retirement of unlanded source branches
- remote archival or provider-backed handoff flows
- replacing the existing clean-task retirement command

______________________________________________________________________

## Decisions

- Extend the shared dirty-worktree handoff module instead of creating a second copy of patch/untracked
  transfer logic.
  The source context changes, but the dirty-scope capture and apply primitives are the same.
- Require `drop_source=True` before `retire_source=True`.
  Retirement must not proceed while the source worktree still carries untransferred dirty state.
- Fail closed when the source branch is unlanded.
  The new path may still preserve the dirty scope into a fresh task branch, but it cannot retire the
  old source branch until the landed invariant is true.

______________________________________________________________________

## Risks / Trade-offs

- Risk: operators might use handoff where direct cleanup would be simpler.
  Mitigation: keep the command explicit and require source-retirement flags separately.
- Risk: dirty source cleanup could run too early.
  Mitigation: verify retirement preconditions before dropping source scope.

______________________________________________________________________

## Migration Plan

- add shared dirty task-worktree handoff helper and CLI wrapper
- add focused unit coverage for transfer, refusal, and retirement behavior
- use the new path to reduce landed dirty-worktree backlog after the change lands

______________________________________________________________________

## Open Questions

- None.

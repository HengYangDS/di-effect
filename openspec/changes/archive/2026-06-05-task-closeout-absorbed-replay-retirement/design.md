# Design

## Context

The task-branch proof lane is a net-effect projection mechanism. It should answer whether the source
task branch can be represented on the canonical integration branch without conflicts, not whether
every source commit survives as a patch-equivalent commit. When `dev` has already absorbed the same
final file state through different commits, `git cherry` can still classify the original task commit
as unique, while `git cherry-pick` stops because the selected commit is empty on the current
integration tree.

## Decisions

- Treat Git's explicit empty cherry-pick stop as an absorbed replay commit, not as a closeout
  failure.
- Use `git cherry-pick --skip` only while Git has already entered this empty cherry-pick state.
- Preserve conflict semantics: non-empty cherry-pick failures still abort and raise.
- Let `closeout_task_branch()` pass `preserve_unlanded=True` to source worktree retirement only
  after `integrate_task_branch()` has returned successfully for this closeout run.

## Boundary

- This change does not publish `task/*` or `integration/*` branches.
- This change does not relax dirty worktree, locked worktree, or manual-review closeout checks.
- This change does not treat arbitrary unlanded branches as landed; the relaxed retirement path is
  reachable only after the local integration proof pass completes.

# Proposal: Harden patch-equivalent task replay

## Why

The local-first branch lifecycle intentionally replays `task/*` commits through `integration/dev`
into `dev` via cherry-pick rather than merging task branch history directly. That means a task
branch can be logically landed without its original commit SHAs becoming ancestors of `dev`.

That distinction matters in two follow-on cases:

- when the same task branch later adds an OpenSpec archive closeout commit and is integrated again;
- when landed-task cleanup needs to decide whether `retire_task_worktree` may safely remove the
  linked task worktree.

Without patch-equivalence awareness, repeat integration tries to replay already-landed commits again
and fails with empty cherry-picks, while task retirement incorrectly treats a cherry-picked task as
still unmerged.

______________________________________________________________________

## What Changes

- Filter task replay commits so repeated `integrate_task_branch` runs replay only commits whose
  patches are not already present in the target integration branch.
- Treat a task branch as landed for cleanup when all of its remaining branch commits are already
  patch-equivalent in the expected primary integration branch, even if the original task SHAs are
  not ancestors.
- Add targeted tests that cover repeated integration and task retirement after cherry-pick-style
  landing.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=task replay and cleanup MUST reason about patch-equivalent
  landed commits when local proof replays task history through cherry-pick; repeated integration
  MUST skip already-landed patches and landed-task retirement MUST accept patch-equivalent landed
  branches; facet:lifecycle=validation,cleanup; facet:surface=cli; facet:consumer=human,agent;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- [`packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch_integration_support.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch_integration_support.py)
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree_retirement.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree_retirement.py)
- [`tests/unit/di_effect_tooling/test_task_branch_integration.py`](../../../../tests/unit/di_effect_tooling/test_task_branch_integration.py)
- [`tests/unit/di_effect_tooling/test_task_worktree_retirement.py`](../../../../tests/unit/di_effect_tooling/test_task_worktree_retirement.py)

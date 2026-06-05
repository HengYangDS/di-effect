# Proposal

## Why

Task closeout can reach a legitimate local state where the source `task/*` commit is not a
patch-equivalent commit in `dev`, but its net file effect has already been absorbed by different
integration commits. In that case Git stops replay with an empty cherry-pick, and the previous
closeout path treated the stop as a hard failure. That leaves a clean task worktree and local task
ref stranded even though the primary checkout already carries the intended repository state.

## What Changes

- Local task closeout skips Git-confirmed empty replay commits and continues source worktree/ref
  retirement after the integration pass proves the net effect is already present.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `control-plane-coordination`: subject=task-branch-closeout; reuse=extend; change=local task
  closeout skips absorbed replay commits and retires the source worktree/ref after integration proof

## Impact

- Affected implementation:

  - `di_effect_tooling.repo.task_branch.support.replay`
  - `di_effect_tooling.repo.task_closeout.closeout`

- Affected tests:

  - `tests/unit/di_effect_tooling/repo/task_branch/support/test_replay.py`
  - `tests/unit/di_effect_tooling/repo/task_closeout/test_closeout.py`

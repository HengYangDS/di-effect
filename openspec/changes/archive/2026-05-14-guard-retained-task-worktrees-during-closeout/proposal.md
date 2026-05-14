# Proposal: Guard retained task worktrees during closeout

---

## Why

As of 2026-05-14, task closeout treats a clean task worktree whose patch has landed in `dev` as a
disposable retirement candidate. That is correct for ordinary task closure, but it is unsafe when an
operator has explicitly retained the worktree for a second purpose after the patch landed.

The failure mode is structural: restoring a branch and linked worktree is not enough if the closeout
audit still classifies it as `ready_to_retire`. The next landed-task cleanup can remove the worktree
and local ref again. The closeout mechanism needs a first-class retention signal, not chat-local
memory or an external instruction.

## What Changes

In scope:

- Parse `git worktree list --porcelain` `locked` rows and expose lock reason metadata.
- Classify landed locked task worktrees as retained rather than ready to retire.
- Serialize retained worktree state in task-closeout audit reports.
- Reject explicit task closeout or landed retirement while the target worktree is locked.
- Cover parsing, audit, retirement, and closeout behavior with focused tests.

Out of scope:

- Changing ordinary clean landed task closeout behavior.
- Introducing a new compatibility wrapper or a second task-retention registry.
- Unlocking or deleting any existing retained worktree.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=retained-task-worktree-closeout-guard; reuse=extend;
  change=locked task worktrees become explicit retained coordination state and are excluded from
  landed-task retirement; facet:surface=cli,docs; facet:lifecycle=runtime,validation;
  facet:authority=repo-local

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/primary/status.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/audit.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/classification.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/closeout.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/retirement.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/cli/audit_task_closeout.py`
  - focused unit tests under `tests/unit/di_effect_tooling/repo/task_*`

- Operational behavior:

  - `git worktree lock --reason ... <path>` becomes the explicit local retention signal.
  - A retained locked worktree remains visible in audit output with the lock reason.
  - Operators must unlock the worktree before closeout can retire it.

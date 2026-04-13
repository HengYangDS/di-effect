# Proposal: Harden dirty task worktree handoff

______________________________________________________________________

## Why

The local-first closeout flow now correctly refuses landed task worktrees that are still dirty, but
the repository still lacks a safe transfer path for those dirty changes. That leaves a gap between
correct classification and practical cleanup: operators can see that the source branch is already
landed, yet they still have to manually copy unfinished changes into a fresh task branch before the
old worktree can be retired.

This change closes that operational gap with a preservation-first handoff command for dirty task
worktrees.

______________________________________________________________________

## What Changes

In scope:

- add a shared handoff helper that copies dirty task-worktree scope into a clean target task
  worktree
- support optional source cleanup and retirement after handoff when the source branch is already
  landed in `dev`
- add a CLI wrapper for the new dirty task-worktree handoff path

Out of scope:

- forcing retirement for unlanded task branches
- changing primary dirty-worktree handoff semantics
- adding remote writes or hosted workflow steps

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=local-first cleanup MUST provide a preservation-first handoff
  path for dirty task worktrees so unfinished local scope can move into a fresh task branch before
  the landed source worktree is retired; facet:lifecycle=closeout; facet:surface=git-scripts

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/dirty_worktree_handoff.py`
  - `scripts/git/handoff_task_worktree.py`
  - `tests/unit/di_effect_tooling/test_dirty_worktree_handoff.py`
  - `tests/unit/scripts/test_handoff_task_worktree.py`

- Interfaces, migrations, or operational risks:

  - low risk; the new path is explicit and opt-in, and normal clean-task retirement remains unchanged

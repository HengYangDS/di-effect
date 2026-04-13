# Proposal: Archive local task-branch refs

______________________________________________________________________

## Why

The repository intentionally preserves `task/*` branches during automatic cleanup because they may
still represent active worktree state or unpublished local history. That default is correct, but it
leaves no safe explicit path for operators who already integrated or superseded a task branch and
now want to clear the local ref without losing recovery data.

The missing piece is a manual local-first archive surface. Operators need one command that writes a
recoverable bundle outside the repository, records enough metadata to explain what was archived, and
only then removes the local ref when deletion is explicitly requested.

______________________________________________________________________

## What Changes

In scope:

- add one repo-local helper that archives local `task/*` refs into a sibling preservation root
- add one CLI wrapper that exposes explicit archive and optional delete behavior from any checkout
- add regression coverage for real-git archive/delete behavior and CLI summary output

Out of scope:

- changing the automatic merged-branch cleanup hook to delete `task/*` refs by default
- deleting or pruning remote refs
- deleting task branches that are still checked out in active linked worktrees

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=explicit task-branch ref cleanup MUST archive recoverable local history before optional ref deletion and MUST reject active worktree-bound task refs; facet:lifecycle=implementation,runtime; facet:surface=cli; facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch_archive.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch_archive.py)
  - [`scripts/git/archive_task_branch_refs.py`](../../../../scripts/git/archive_task_branch_refs.py)
  - [`tests/unit/di_effect_tooling/test_task_branch_archive.py`](../../../../tests/unit/di_effect_tooling/test_task_branch_archive.py)
  - [`tests/unit/scripts/test_archive_task_branch_refs.py`](../../../../tests/unit/scripts/test_archive_task_branch_refs.py)

- Interfaces, migrations, or operational risks:

  - operators must opt into deletion with `--delete`; archive-only remains the safer default
  - shared documentation surfaces stay unchanged in this task branch because they are already dirty
    in the primary checkout and would widen the unrelated conflict surface

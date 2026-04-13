# Proposal: Harden task closeout review guards

______________________________________________________________________

## Why

The local-first task closeout flow now has explicit audit and closeout commands, but the readiness
classification is still too permissive for long-lived branches. A clean `task/*` worktree with many
unlanded commits, heavy drift from `dev`, or multiple active OpenSpec changes is currently reported
as `ready_to_close`, even when the closeout attempt is likely to require manual triage.

That mismatch creates avoidable confusion: operators see a branch marked as closeout-ready, run the
canonical closeout command, and only then discover that the branch is really a stale omnibus lane
that should be rebased, split, or archived deliberately.

______________________________________________________________________

## What Changes

In scope:

- classify oversized or stale unlanded task branches as `review` instead of `ready_to_close`
- treat multiple active OpenSpec changes in one task worktree as a scope-review signal
- make the explicit `closeout_task_branch` command fail closed when audit classification already
  says manual review is required

Out of scope:

- automatically rebasing or splitting stale task branches
- changing branch integration semantics for normal small clean task branches
- adding remote writes or hosted workflow coupling

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=task closeout audit and closeout surfaces MUST fail closed
  for stale or over-scoped local task branches instead of advertising them as directly
  closeout-ready; facet:lifecycle=closeout; facet:surface=git-scripts

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout.py`
  - `tests/unit/di_effect_tooling/test_task_closeout.py`

- Interfaces, migrations, or operational risks:

  - low risk; normal clean/small task branches keep the same local-first closeout path

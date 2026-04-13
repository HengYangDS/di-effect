# Tasks: Harden task closeout flow

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the root cause is fragmented closeout surfaces plus missing task-branch audit
  coverage, not a one-off dirty worktree.
- [x] 0.2 Confirm the change stays under `control-plane-coordination`.
- [x] 0.3 Confirm the design keeps the existing low-level git helpers and adds only explicit
  wrappers.

______________________________________________________________________

## Implementation

- [x] 1.1 Add shared task-closeout audit and closeout helpers under `di_effect_tooling.repo`.
- [x] 1.2 Add `python -m scripts.git.audit_task_closeout` with machine-readable report output.
- [x] 1.3 Add `python -m scripts.git.closeout_task_branch` that composes integration with guarded
  retirement or ref-only archival.
- [x] 1.4 Update local-first workflow docs and script inventories to recommend the explicit
  closeout command.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit tests for the new helper module and script wrappers.
- [x] 2.2 Run `openspec validate --changes` and `python -m scripts.sync.sync_cli_inventory`.
- [x] 2.3 Run `git diff --check` and confirm the change leaves the existing low-level helpers
  behavior intact.

# Tasks: Harden task worktree retirement cleanup

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the remaining local-first workflow gap is landed-task retirement, not task
  creation, integration, submit export, or ref-only archive preservation.
- [x] 0.2 Keep the cleanup surface conservative by failing closed on dirty, unmerged, and
  self-retiring task worktrees.

______________________________________________________________________

## Implementation

- [x] 1.1 Add a repo-local helper that removes one landed clean linked task worktree and then
  archives the backing local `task/*` ref.
- [x] 1.2 Add a tracked CLI entrypoint for guarded task-worktree retirement.
- [x] 1.3 Update contributor, IDE, and runbook docs so post-landing cleanup prefers the new retire
  command and uses ref-only archive cleanup as the fallback.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit tests for the new task-worktree retirement helper and CLI.
- [x] 2.2 Re-run adjacent task-branch archive/integration/export/create script tests to confirm the
  local-first workflow still passes around the new cleanup surface.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the new retire command lands and the live spec is synced.

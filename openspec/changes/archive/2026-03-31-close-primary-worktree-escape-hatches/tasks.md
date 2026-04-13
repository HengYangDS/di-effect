# Tasks: Close Primary Worktree Escape Hatches

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the change stays scoped to local commit-entry enforcement and local-first branch integration, not hosted CI policy.
- [x] 0.2 Confirm capability routing stays under `control-plane-coordination` only.
- [x] 0.3 Confirm the design keeps one primary checkout, linked task worktrees, and one linked integration worktree as distinct roles.

______________________________________________________________________

## Implementation

- [x] 1.1 Add one shared commit-entry hook guard path and wire `.githooks/prepare-commit-msg` to it.
- [x] 1.2 Add integration-worktree bootstrap helpers for the canonical local integration checkout.
- [x] 1.3 Add one local-first integration script for `task/* -> dev` replay and optional `dev -> master` promotion.
- [x] 1.4 Update docs, runbook entries, and governance registrations for the new hook and script.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted hook and integration-script unit coverage.
- [x] 2.2 Run OpenSpec completeness validation for the active change.
- [x] 2.3 Recheck worktree state so the primary checkout remains on `dev` after implementation.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the local-first workflow is validated and merged.

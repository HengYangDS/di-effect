# Tasks: Harden task submission flow

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

- Refactored the task integration helper so replay/proof logic is shared by local landing and
  submit export.
- Added the tracked `export_submit_branch` CLI and submit-branch result model.
- Hardened `pre-push` to block raw `task/*`, `integration/*`, and direct protected-branch
  publication by default.
- Extended hosted branch-promotion checks so merge requests must follow `submit/* -> dev -> master`.
- Added targeted unit coverage for submit export and branch publication policy.
- Repaired the `origin/dev` backport test fixtures so hook-isolated git plumbing remains covered
  after the shared integration support extraction.
- Bootstrapped hook entrypoints from the active worktree so `pre-commit`/`pre-push` stop importing
  repo Python modules from unrelated editable-install checkouts.
- Updated contributor, IDE, runbook, and script-surface docs to describe the unified branch model.

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the branch lifecycle vocabulary stays `task/* -> integration/dev -> submit/* -> dev -> master`.
- [x] 0.2 Route the workflow hardening through the existing task integration helper and pre-push hook instead of inventing a second collaboration dialect.

______________________________________________________________________

## Implementation

- [x] 1.1 Refactor the task integration helper so replay/proof logic can serve both local landing and submit-branch export.
- [x] 1.2 Add one tracked `export_submit_branch` CLI that materializes `submit/*` from the integration proof result and optionally pushes it.
- [x] 1.3 Harden pre-push so `task/*`, `integration/*`, and direct protected-branch publication fail closed unless explicitly overridden.
- [x] 1.4 Update command help and repository docs so offline and online workflows share one state model.

______________________________________________________________________

## Validation

- [x] 2.1 Add or update targeted unit coverage for replay/export behavior and pre-push branch guards.
- [x] 2.2 Run targeted OpenSpec and pytest validation for the new workflow surfaces.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the hardened submit workflow is validated and merged.

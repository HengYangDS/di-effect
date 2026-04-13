# Tasks: Audit worktree residue

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the scope stays read-only and routes the audit under `control-plane-coordination`.

______________________________________________________________________

## Implementation

- [x] 1.1 Add the worktree residue audit CLI under `scripts/maintenance/`.
- [x] 1.2 Classify registered worktrees, review-only sibling directories, and low-risk temp residue.
- [x] 1.3 Add focused unit coverage for parsing and classification helpers.
- [x] 1.4 Sync the CLI inventory for the new command surface.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit validation for the new audit script.
- [x] 2.2 Run `openspec validate --changes` with the delta in place.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the residue audit lands on the integration branch.

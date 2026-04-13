# Tasks: Clean Up OpenSpec Workspace Residue

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-04-02

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions and cleanup boundary.

______________________________________________________________________

## Implementation

- [x] 1.1 Add a repo-local maintenance command that reports fileless active-change shell residue.
- [x] 1.2 Add apply-mode cleanup that removes only fileless shell directories under `openspec/changes/`.
- [x] 1.3 Add targeted unit tests for detection, strict check mode, and apply mode.
- [x] 1.4 Update OpenSpec workflow guidance and live capability specs for the residue pattern.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted validation for the new cleanup command and OpenSpec change completeness.
- [x] 2.2 Use the cleanup command against the primary checkout residue and verify official plus repo-local OpenSpec views agree.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the cleanup command lands on the integration branch.

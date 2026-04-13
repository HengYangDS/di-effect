# Tasks: Scope proof lanes to CI diffs

______________________________________________________________________

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the slice is limited to hosted precommit and raw gitleaks diff scoping plus
  matching consistency policy updates.

______________________________________________________________________

## Implementation

- [x] 1.1 Scope hosted GitHub and GitLab `precommit` jobs to the resolved CI diff manifest.
- [x] 1.2 Scope hosted GitHub and GitLab raw `gitleaks` binary scans to the resolved CI commit
  range.
- [x] 1.3 Update CI template consistency policy and targeted regression coverage for the new scoped
  tokens.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted CI sync, CI consistency tests, and OpenSpec completeness checks.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the diff-scoping follow-up lands on `dev`.

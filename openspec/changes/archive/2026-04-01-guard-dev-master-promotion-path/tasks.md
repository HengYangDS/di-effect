# Tasks: Guard dev -> master promotion path

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the repository rule is `task/* -> dev -> master` and that direct task-to-master
  promotion created the governance gap.
- [x] 0.2 Route the fix to `proof-lane-execution` instead of inventing a second CI-policy dialect.

______________________________________________________________________

## Implementation

- [x] 1.1 Add one tracked branch-promotion policy file for release and integration branch roles.
- [x] 1.2 Add one shared policy helper and one CI-facing branch-promotion check script.
- [x] 1.3 Wire the guard into `run_policy` so hosted CI and local CI emulation share one execution
  path.
- [x] 1.4 Update contributor and governance docs to state that `master` only accepts promotions
  from `dev`.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit and OpenSpec validation for the new guard.
- [x] 2.2 Run the fast policy lane to prove the guard composes cleanly with existing checks.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the branch-promotion guard is validated and merged.

# Tasks: Harden local control-plane task guards

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the remaining gap is local-first coordination safety, not missing provider
  plumbing.
- [x] 0.2 Keep `YouTrack` mutation explicit instead of adding hidden dual writes to the `agents`
  CLI.

______________________________________________________________________

## Implementation

- [x] 1.1 Require an explicit reason when task intake or task move enters `blocked`.
- [x] 1.2 Reject claims that reuse a checkout already carrying another active non-stale task claim.
- [x] 1.3 Reject foreign active overlap unless the shared-file ownership contract is valid.
- [x] 1.4 Update tracked coordination docs to state the explicit provider mirror boundary.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted CLI/command/provider tests for the guardrail change set.
- [x] 2.2 Run `python -m scripts.run.run_policy --mode fast --changed-only`.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the guardrails are validated and merged.

# Tasks: Guard section-governance CLI config surface

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-30

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the failure is a CLI surface collision, not a section-governance rule change.
- [x] 0.2 Route the fix to `proof-lane-execution` instead of inventing a separate config-governance
  capability.
- [x] 0.3 Record the boundary decision that shared `--config` remains canonical and the local
  policy path moves to a distinct flag.

______________________________________________________________________

## Implementation

- [x] 1.1 Rename the section-governance policy path flag from `--config` to `--policy-config`
  while preserving downstream option normalization.
- [x] 1.2 Add regression coverage that proves `--help` exposes both config surfaces without
  duplicate-parameter warnings.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted lint and unit validation for the CLI surface fix.
- [x] 2.2 Run `python -m scripts.run.run_policy --mode fast --changed-only` with the tracked
  OpenSpec delta in place and record the result.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the CLI surface fix is merged.

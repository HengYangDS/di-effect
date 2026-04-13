# Tasks: Add explicit authority projection command

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the missing piece is an explicit projection surface, not hidden provider writes.
- [x] 0.2 Reuse the existing provider adapter and mirror model instead of creating a second
  projection algorithm.

______________________________________________________________________

## Implementation

- [x] 1.1 Add shared state-mirror planning and apply helpers under `di_effect_tooling`.
- [x] 1.2 Add `agents cli project` as the explicit authority-projection command.
- [x] 1.3 Keep `project` dry-run by default and require `--apply` for provider mutations.
- [x] 1.4 Update tracked coordination docs to point operators to the new explicit command.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted `agents` CLI and work-tracking script tests for the projection path.
- [x] 2.2 Run `openspec validate --changes`.
- [x] 2.3 Run `python -m scripts.run.run_policy --mode fast --changed-only`.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the explicit projection command is validated and merged.

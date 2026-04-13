# Tasks: Align YouTrack smoke diagnostics

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-02

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm the design choice to keep the change inside `runtime-readiness`.

______________________________________________________________________

## Implementation

- [x] 1.1 Add a YouTrack-specific smoke hint for non-local plain HTTP endpoint rejection.
- [x] 1.2 Update the focused smoke unit tests to cover the new hint and canonical local port
  examples.
- [x] 1.3 Align `tools/youtrack/README.md` with `.env.tools.local`, generated `--allow-http`
  behavior, and the canonical local port note.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted smoke tests for the changed diagnostics.
- [x] 2.2 Run OpenSpec completeness and change validation for the active change.

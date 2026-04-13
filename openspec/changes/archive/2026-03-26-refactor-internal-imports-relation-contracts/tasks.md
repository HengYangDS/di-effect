# Tasks: Refactor Internal Import Contracts To Typed Boundary Relations

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-03-26

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions and split-gate migration posture.

______________________________________________________________________

## Implementation

- [x] 1.1 Replace `internal_imports.toml` with canonical typed import boundary contracts and RepoOS
  loader validation.
- [x] 1.2 Split `check_internal_imports.py` into canonical package-import and import-boundary
  checks while preserving legacy compatibility entrypoints.
- [x] 1.3 Remove sync-generated path package allowlists from the canonical policy workflow and
  update `run_policy` to the new MECE gates.
- [x] 1.4 Update config layout, generated inventories, and reference docs to the new canonical
  contract names.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit tests for import boundary policy loading, canonical check scripts, and
  `run_policy` labels.
- [x] 2.2 Run OpenSpec validation plus targeted docs and machine-doc governance checks for the new
  contract surfaces, then synchronize task state.

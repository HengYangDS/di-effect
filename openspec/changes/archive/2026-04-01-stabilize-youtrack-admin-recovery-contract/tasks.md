# Tasks: Stabilize YouTrack admin recovery contract

______________________________________________________________________

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

- Removed direct package dependence on script-only CLI runtime helpers in the recovery module.
- Kept the package recovery entrypoint compatible with policy gates and typed validation.
- Updated operator-facing docs to point at the tracked env file path.

______________________________________________________________________

## Change Preparation

- [x] 0.1 Route the change through `runtime-readiness` instead of inventing a new capability.

______________________________________________________________________

## Implementation

- [x] 1.1 Keep the package recovery module reusable from script and runtime-manager surfaces.
- [x] 1.2 Align docs and package metadata with the stabilized recovery contract.

______________________________________________________________________

## Validation

- [x] 2.1 Re-run policy and targeted tests with the updated recovery implementation.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the recovery contract fix is merged.

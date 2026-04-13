# Tasks: Work-Tracking Provider Env Overlay Readiness

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the change stays within `runtime-readiness` and does not introduce a new capability.
- [x] 0.2 Limit the behavior change to provider-status env loading and pass-through.

______________________________________________________________________

## Implementation

- [x] 1.1 Add tracked env overlay CLI options to `scripts.run.run_work_tracking_provider`.
- [x] 1.2 Load the merged work-tracking env before readiness and runtime probes.
- [x] 1.3 Update targeted unit tests for env overlay pass-through.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted format, unit-test, and live provider checks against the local YouTrack runtime.
- [x] 2.2 Archive the change after integration and live spec synchronization.

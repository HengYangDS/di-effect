# Tasks: YouTrack Runtime Manager Recovery

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the change stays within local YouTrack runtime readiness and admin convergence.
- [x] 0.2 Route the work to `runtime-readiness` instead of introducing a new capability.
- [x] 0.3 Record the package-owned recovery plus thin-wrapper boundary in the design artifact.

______________________________________________________________________

## Implementation

- [x] 1.1 Move the YouTrack admin recovery implementation into
  `di_effect_tooling.work_tracking.youtrack_admin_recovery`.
- [x] 1.2 Keep `scripts/run/run_youtrack_admin_recovery.py` as a thin CLI wrapper and update
  `scripts.maintenance.manage_youtrack_runtime` to call the package module.
- [x] 1.3 Route the `youtrack` tool-stack `doctor` / `recover` actions through the runtime-manager
  launcher and update docs/env examples to match the canonical admin recovery contract.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted lint, format, and unit-test checks for the runtime-manager and recovery
  surfaces.
- [x] 2.2 Run live `manage_youtrack_runtime doctor` / `recover` smokes against the local YouTrack
  runtime.
- [x] 2.3 Archive the change after integration and live spec synchronization.

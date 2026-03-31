# Tasks: YouTrack Runtime Manager Recovery

---

## Status

- State: implemented
- Progress: 8/9 completed
- Last Updated: 2026-03-31

---

## Change Preparation

- [x] 0.1 Confirm the change stays within local YouTrack runtime readiness and admin convergence.
- [x] 0.2 Route the work to `runtime-readiness` instead of introducing a new capability.
- [x] 0.3 Record the package-owned recovery plus thin-wrapper boundary in the design artifact.

---

## Implementation

- [x] 1.1 Move the YouTrack admin recovery implementation into
  `di_effect_tooling.work_tracking.youtrack_admin_recovery`.
- [x] 1.2 Keep `scripts/run/run_youtrack_admin_recovery.py` as a thin CLI wrapper, normalize
  parameter errors at the wrapper boundary, and update
  `scripts.maintenance.manage_youtrack_runtime` to call the package module.
- [x] 1.3 Route the `youtrack` tool-stack `doctor` / `recover` actions through the runtime-manager
  launcher and update docs/env examples to match the canonical admin recovery contract.

---

## Validation

- [x] 2.1 Run targeted lint, format, and unit-test checks for the runtime-manager and recovery
  surfaces.
- [x] 2.2 Run live `manage_youtrack_runtime doctor` / `recover` smokes against the local YouTrack
  runtime.
- [ ] 2.3 Archive the change after integration and live spec synchronization.

# Tasks: Stabilize YouTrack admin recovery contract

---

## Status

- State: implemented
- Progress: 4/5 completed
- Last Updated: 2026-04-01

---

## Completed Work

- Removed direct package dependence on script-only CLI runtime helpers in the recovery module.
- Kept the package recovery entrypoint compatible with policy gates and typed validation.
- Updated operator-facing docs to point at the tracked env file path.

---

## Change Preparation

- [x] 0.1 Route the change through `runtime-readiness` instead of inventing a new capability.

---

## Implementation

- [x] 1.1 Keep the package recovery module reusable from script and runtime-manager surfaces.
- [x] 1.2 Align docs and package metadata with the stabilized recovery contract.

---

## Validation

- [x] 2.1 Re-run policy and targeted tests with the updated recovery implementation.

---

## Closeout

- [ ] 3.1 Archive the change after the recovery contract fix is merged.

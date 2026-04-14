# Tasks: Land Tao System Kernel - Phase 4 Fold (Package Topology Convergence)

---

## Status

- State: in-progress
- Progress: 7/10 completed
- Last Updated: 2026-04-14

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions (lightweight fold of thin wrappers).

---

## Implementation

- [x] 1.1 Migrate `InvocationContext` to `di-effect-core.runtime.invocation`.
- [x] 1.2 Migrate `bidict` and text helpers to `di-effect-stdlib`.
- [x] 1.3 Erase thin wrapper packages (`surface`, `collections`, `text`) and update governance configs.
- [ ] 1.4 Pivot to `di-effect-events` folding into `di-effect-orchestration`.
- [ ] 1.5 Activate Phase 3 blocking gates (left-shift governance).

---

## Validation

- [x] 2.1 Run unit tests for migrated logic (10 tests passed).
- [ ] 2.2 Verify package metadata and import boundary consistency repo-wide.
- [ ] 2.3 Run full `just check` quality gate.

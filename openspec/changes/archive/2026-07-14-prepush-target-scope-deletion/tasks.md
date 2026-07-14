# Tasks: Pre-Push Target Scope Deletion

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-07-14

---

## Change Preparation

- [x] 0.1 Confirm the push failure arises from status-neutral paths entering target-side activation.
- [x] 0.2 Route the scope-separation invariant to `proof-lane-execution`.
- [x] 0.3 Preserve raw planning semantics and reject a deletion-specific activation exception.

---

## Implementation

- [x] 1.1 Add a target-side pre-push collector while retaining the raw planning collector.
- [x] 1.2 Bind target-side paths only to governance-fact materialization and fail closed on drift.

---

## Validation

- [x] 2.1 Run focused pre-push hook helper regressions.
- [x] 2.2 Verify the actual recovery submit range separates raw and target-side scope.
- [x] 2.3 Run changed-scope policy and validate the active OpenSpec change.

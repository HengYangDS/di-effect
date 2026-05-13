# Tasks: Harden Decision Update Authoring Safety

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-13

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions for source-version validation, dry-run behavior, and weak
  evidence rejection.

---

## Implementation

- [x] 1.1 Add `--from-version` and `--dry-run` to the canonical decision update command surface.
- [x] 1.2 Enforce source-version matching and no-write dry-run behavior in the update runtime.
- [x] 1.3 Reject placeholder or generic authority/evidence text before mutating ADR/DEC records.
- [x] 1.4 Refresh command-plane examples and ADR/DEC operating guidance for the stricter contract.

---

## Validation

- [x] 2.1 Run targeted unit and command-plane validation for the changed behavior.
- [x] 2.2 Run OpenSpec, decision, inventory, policy, and closeout validation.

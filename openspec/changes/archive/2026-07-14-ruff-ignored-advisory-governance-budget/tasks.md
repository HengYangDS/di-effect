# Tasks: Restore Strict Ruff Advisory No-Growth

---

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-07-14

---

## Change Preparation

- [x] 0.1 Confirm the failing strict advisory dimension and retain the no-budget-change boundary.
- [x] 0.2 Route the change to `proof-baseline` and add the matching delta requirement.
- [x] 0.3 Record the minimal source-repair and rollback decision.

---

## Implementation

- [x] 1.1 Split the Python epoch blocker-reason literal that introduced the excess `E501`.

---

## Validation And Closeout

- [x] 2.1 Prove the strict ignored-advisory budget returns to 29/29 and run focused epoch tests.
- [x] 2.2 Run changed-scope policy and OpenSpec validation, then archive the completed change.

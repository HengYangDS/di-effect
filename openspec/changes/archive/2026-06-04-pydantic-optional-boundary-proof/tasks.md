# Tasks: Pydantic Optional Boundary Proof

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-04

---

## Change Preparation

- [x] 0.1 Confirm prior optional Pydantic boundary proof and isolate the remaining exception
  liveness gap.
- [x] 0.2 Add OpenSpec runtime-readiness delta for active, dependency-backed profile exceptions.

---

## Implementation

- [x] 1.1 Extend Pydantic lock policy validation to inspect declared exception bounds after lock
  resolution.
- [x] 1.2 Reject stale exceptions whose matching lock no longer pins Pydantic below the base floor.
- [x] 1.3 Reject exceptions whose declared upstream dependency is absent from the matching lock.

---

## Validation

- [x] 2.1 Add focused negative tests for stale and dependency-missing profile exceptions.
- [x] 2.2 Run focused tests, policy checks, OpenSpec checks, docs checks, archive checks, skill
  checks, and changed-scope policy gates.

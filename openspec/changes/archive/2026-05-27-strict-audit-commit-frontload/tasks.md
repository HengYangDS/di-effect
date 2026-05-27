# Tasks: Strict Audit Commit Frontload

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-27

---

## Change Preparation

- [x] 0.1 Confirm the failure root cause is commit/push gate placement, not remote runner behavior.
- [x] 0.2 Record the no-exemption scope and reuse decision.

---

## Implementation

- [x] 1.1 Repair existing strict Vale prose violations.
- [x] 1.2 Add explicit file-scoped strict Vale support to `strict-audits`.
- [x] 1.3 Wire strict Vale changed-file checks into fast and full pre-commit configs.
- [x] 1.4 Add focused unit tests.
- [x] 1.5 Update proof-baseline spec coverage.

---

## Validation

- [x] 2.1 Run focused tests and strict Vale file-scope checks.
- [x] 2.2 Run OpenSpec, docs, layout, and changed-scope policy checks.

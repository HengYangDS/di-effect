# Tasks: CI Bootstrap Download Resilience And Runner Parity

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-08

---

## Change Preparation

- [x] 1.1 Add OpenSpec proof-lane delta for resumable external CI downloads.
- [x] 1.2 Confirm existing CI bootstrap helpers remain the authority and no new wrapper is needed.

## Implementation

- [x] 2.1 Extend the shared external download helper with partial resume and low-speed controls.
- [x] 2.2 Update focused CI contract tests for the helper behavior.
- [x] 2.3 Update CI documentation with the new bounded download contract.

## Validation

- [x] 3.1 Run focused CI bootstrap tests and shell checks.
- [x] 3.2 Run OpenSpec, docs, skill, and changed-scope policy gates.

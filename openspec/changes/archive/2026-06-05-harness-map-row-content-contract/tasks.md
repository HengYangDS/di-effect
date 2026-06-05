# Tasks: harness-map-row-content-contract

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-06-05

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions for local deterministic validation.

---

## Implementation

- [x] 1.1 Add row-content validation helpers to the agent harness surface-map doctor.
- [x] 1.2 Require valid map and evidence dates, with external evidence dates bounded by
  `last_updated`.
- [x] 1.3 Require external reference, conversation constraint, completeness test, and coverage
  finding rows to carry auditable content.
- [x] 1.4 Update focused fixtures for the stricter valid-map contract.

---

## Validation

- [x] 2.1 Run focused agent-harness unit tests.
- [x] 2.2 Run harness governance checks and OpenSpec validation.

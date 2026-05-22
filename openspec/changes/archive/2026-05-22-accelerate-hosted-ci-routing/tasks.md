# Tasks: Accelerate Hosted CI Routing

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-05-22

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Record the design decision to use hosted-provider-native routing instead of a parallel
  workflow layer.

---

## Implementation

- [x] 1.1 Add GitLab path-aware rules and non-serialized heavyweight lanes.
- [x] 1.2 Remove unnecessary GitHub policy dependencies and add same-ref cancellation.
- [x] 1.3 Synchronize generated hosted CI projections.

---

## Validation

- [x] 2.1 Run hosted template sync checks and GitLab lint.
- [x] 2.2 Run focused CI template tests and fast policy.

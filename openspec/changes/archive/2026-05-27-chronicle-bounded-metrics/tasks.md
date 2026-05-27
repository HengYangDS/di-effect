# Tasks: Bound Chronicle Workflow Metrics Reads

---

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-05-27

---

## Change Preparation

- [x] 0.1 Confirm the gap is a read-shape issue in workflow metrics, not a need for a new datastore.
- [x] 0.2 Add an OpenSpec delta for bounded Chronicle workflow metrics.

---

## Implementation

- [x] 1.1 Switch weekly metrics to a row+byte-bounded Chronicle tail read.
- [x] 1.2 Retain metrics window metadata and update focused tests.

---

## Validation

- [x] 2.1 Run focused tests, skill gates, OpenSpec checks, docs checks, and changed-scope policy.

# Tasks: CI Evidence Freshness Scan

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-30

---

## Change Preparation

- [x] 0.1 Confirm current gap from retained CI evidence missing latest public branch observations.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm JSONL/storage boundary and no-provider-call scanner boundary.

---

## Implementation

- [x] 1.1 Add public ref SHA resolution for local evidence comparisons.
- [x] 1.2 Detect missing same-ref/SHA public branch success observations in retained remote CI
  evidence.
- [x] 1.3 Route the freshness residual through existing CI runtime skill evidence and convergence
  next gate.
- [x] 1.4 Add focused missing-and-closed freshness regression tests.

---

## Validation

- [x] 2.1 Run focused tests, skill scan/proof, OpenSpec validation, docs checks, and changed-scope
  policy.
- [x] 2.2 Archive the change, rerun post-archive checks, commit, closeout, push, and observe
  `dev`/`master` GitLab CI.

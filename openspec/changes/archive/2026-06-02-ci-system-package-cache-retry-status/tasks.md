# Tasks: CI System Package Cache Retry Status

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-02

## 1. Implementation

- [x] 1.1 Fix system-package retry status capture.
- [x] 1.2 Persist apt lists and archives under the hosted dependency cache.
- [x] 1.3 Seed the apt cache path with visible GitLab cache sentinels.
- [x] 1.4 Keep generated GitLab projection aligned with the hosted template.

## 2. Specification

- [x] 2.1 Update proof-lane-execution for apt cache and retry semantics.
- [x] 2.2 Validate the OpenSpec change and spec deltas.

## 3. Verification

- [x] 3.1 Add focused tests for cold and warm apt cache behavior.
- [x] 3.2 Run focused tests, template sync, docs/OpenSpec gates, skills gates, and changed-scope
  policy.

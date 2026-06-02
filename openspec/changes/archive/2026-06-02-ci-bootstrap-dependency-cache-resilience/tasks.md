# Tasks: CI Bootstrap Dependency Cache Resilience

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-02

## 1. Implementation

- [x] 1.1 Add a shared CI system-package helper with strict apt update retry semantics.
- [x] 1.2 Route GitLab hosted and emulator package bootstrap through the helper.
- [x] 1.3 Make Node bootstrap prefer a verified official binary archive cached under
  `var/cache/node`.
- [x] 1.4 Add the Node archive cache to hosted GitLab dependency cache surfaces.

## 2. Specification

- [x] 2.1 Update the proof-lane-execution spec delta for cache-aware CI bootstrap.
- [x] 2.2 Validate the OpenSpec change and spec deltas before archive.

## 3. Verification

- [x] 3.1 Run focused CI bootstrap/template tests.
- [x] 3.2 Run template sync check, docs/OpenSpec gates, skills gates, and changed-scope policy.

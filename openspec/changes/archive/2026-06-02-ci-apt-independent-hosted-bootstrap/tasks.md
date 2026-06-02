# Tasks: CI Apt Independent Hosted Bootstrap

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-06-02

## 1. Implementation

- [x] 1.1 Move hosted GitLab default jobs off the slim Python image.
- [x] 1.2 Make Node binary bootstrap install system packages only when missing.
- [x] 1.3 Make ShellCheck bootstrap prefer a cached official release binary.
- [x] 1.4 Keep Mermaid browser bootstrap diff-aware without selecting on generic CI changes.
- [x] 1.5 Update CI runtime policy enforcement for the hosted default image.

## 2. Specification

- [x] 2.1 Update proof-lane-execution and runtime-readiness for apt-independent hosted bootstrap
  semantics.
- [x] 2.2 Validate the OpenSpec change and spec deltas.

## 3. Verification

- [x] 3.1 Add focused tests for image, cache, Node, ShellCheck, and Mermaid selection contracts.
- [x] 3.2 Run focused tests, template sync, docs/OpenSpec gates, skills gates, and changed-scope
  policy.

# Tasks

---

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-06-06

---

## 1. Implementation

- [x] 1.1 Add a local Python CLI helper for exact dev-requirement pin lookup.
- [x] 1.2 Emit a non-blocking advisory when the current Ruff package version differs from the pinned
  dev requirement.
- [x] 1.3 Emit a non-blocking advisory when the resolved ty executable version differs from the
  pinned dev requirement.

## 2. Verification

- [x] 2.1 Add unit coverage for pin loading and Ruff/ty version mismatch advisory behavior.
- [x] 2.2 Run focused Ruff, mypy, ty, OpenSpec, and policy checks.

# Tasks

---

## Status

- State: archived
- Progress: 4/4 completed
- Last Updated: 2026-06-06

---

## 1. Implementation

- [x] 1.1 Resolve the expected mypy version from the canonical dev requirements pin.
- [x] 1.2 Emit a non-blocking advisory when the selected interpreter reports a different mypy
  version.

## 2. Verification

- [x] 2.1 Add mypy runtime tests for pin loading and version mismatch advisory behavior.
- [x] 2.2 Run focused Ruff, mypy, ty, OpenSpec, and policy checks.

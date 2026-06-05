# Tasks: Core Ty Upgrade Diagnostics

---

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-06-06

---

## Change Preparation

- [x] 0.1 Confirm the upgraded `ty` diagnostics in `di-effect-core`.

---

## Implementation

- [x] 1.1 Add an explicit runtime `type` guard before primitive target metadata access.
- [x] 1.2 Declare global injector TTL cache generic parameters.

---

## Validation

- [x] 2.1 Run `di-effect repo check quality ty packages/di-effect-core`.
- [x] 2.2 Run focused mypy, ruff, and global-cache unit tests.

# Tasks: py312-portability-import-gate-cleanup

---

## Status

- State: archived
- Progress: 4/4 completed
- Last Updated: 2026-06-05

---

## Implementation

- [x] Rename active portability-import scope helpers and constants away from `compat_import`.
- [x] Replace retired portability cache env usage in active automation profiles.
- [x] Make the portability-import proof reject `typing_extensions` imports by default.

---

## Validation

- [x] Run focused portability-import tests and lint.
- [x] Run portability import proof, retired-term proof, OpenSpec, and diff hygiene checks.

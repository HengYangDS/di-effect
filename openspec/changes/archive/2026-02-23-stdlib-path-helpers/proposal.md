---
id: CHG-20260223-stdlib-path-helpers
status: accepted
owner: unassigned
date: 2026-02-23
summary: Added stdlib filesystem path helpers for normalization/formatting.
links:
  spec:
  decision:
ssot_refs: []
---

# Stdlib Path Helpers

---

## Summary

- Added stdlib filesystem path helpers for normalization/formatting.
- Consolidated path enumeration into stdlib path scan helpers.
- Updated scripts to import path scan helpers from stdlib.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/io/paths.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/io/paths.py)
- [scripts/\*\*](../../../../scripts)
- `scripts/_shared/_script_utils.py`

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- Run doc-related script checks as needed.

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Scripts now import `di_effect_stdlib.io.path_scan` (via `iter_repo_paths_by_suffix`).

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

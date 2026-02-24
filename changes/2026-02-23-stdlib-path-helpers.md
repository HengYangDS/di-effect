# Stdlib Path Helpers

## Date

2026-02-23

---

## Summary

- Added stdlib filesystem path helpers for normalization/formatting.
- Consolidated path enumeration into stdlib path scan helpers.
- Updated scripts to import path scan helpers from stdlib.

---

## Impacted Modules

- `packages/di-effect-stdlib/src/di_effect_stdlib/io/paths.py`
- `scripts/**`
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

## Migration Notes

- Scripts now import `di_effect_stdlib.io.path_scan` (via `iter_repo_paths_by_suffix`).

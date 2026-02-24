# Stdlib Path Helpers

## Date

2026-02-23

---

## Summary

- Added stdlib filesystem path helpers for normalization/formatting.
- Promoted text path enumeration into stdlib text helpers.
- Updated scripts to import text path helpers from stdlib.

---

## Impacted Modules

- `packages/di-effect-stdlib/src/di_effect_stdlib/io/paths.py`
- `packages/di-effect-stdlib/src/di_effect_stdlib/text/paths.py`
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

- Scripts now import `di_effect_stdlib.text.paths` (via `iter_text_paths`).

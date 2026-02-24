# Stdlib Requirement Parser Consolidation

## Date

2026-02-24

---

## Summary

- Removed the duplicate requirement-name parser from `scripts/_shared/_script_utils.py` and rely on
  `di_effect_stdlib.packaging.requirements`.
- Extended the stdlib parser to normalize direct-reference specs (`name @ url`).
- Added unit tests for requirement parsing behavior.

---

## Impacted Modules

- `packages/di-effect-stdlib/src/di_effect_stdlib/packaging/requirements.py`
- `scripts/_shared/_script_utils.py`
- `tests/unit/di_effect_stdlib/test_packaging_requirements.py`

---

## Spec Delta

- None.

---

## Risks

- Low: callers that expect raw direct-reference strings now receive only the normalized name.

---

## Validation

- `python -m pytest tests/unit/di_effect_stdlib/test_packaging_requirements.py --no-cov`

---

## Migration Notes

- None.

---
id: CHG-20260224-stdlib-requirements-parser
status: accepted
owner: unassigned
date: 2026-02-24
summary: Removed the duplicate requirement-name parser from `scripts/_shared/_script_utils.py` and rely on `di_effect_stdlib.packaging.requirements`.
links:
  spec:
  decision:
ssot_refs: []
---

# Stdlib Requirement Parser Consolidation

---

## Summary

- Removed the duplicate requirement-name parser from `scripts/_shared/_script_utils.py` and rely on
  `di_effect_stdlib.packaging.requirements`.

- Extended the stdlib parser to normalize direct-reference specs (`name @ url`).
- Added unit tests for requirement parsing behavior.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/packaging/requirements.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/packaging/requirements.py)
- `scripts/_shared/_script_utils.py`
- [tests/unit/di_effect_stdlib/test_packaging_requirements.py](../../../../tests/unit/di_effect_stdlib/test_packaging_requirements.py)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

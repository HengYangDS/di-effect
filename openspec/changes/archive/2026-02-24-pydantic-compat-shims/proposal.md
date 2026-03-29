---
id: CHG-20260224-pydantic-compat-shims
status: accepted
owner: unassigned
date: 2026-02-24
summary: Added compat helpers for pydantic version detection and error normalization.
links:
  spec:
  decision:
ssot_refs: []
---

# Pydantic Compat Shims

---

## Summary

- Added compat helpers for pydantic version detection and error normalization.
- Unified stdlib config loaders and validator adapters to use shared compat helpers.
- Added pydantic compat tests and documented shared extras.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-compat/src/di_effect_compat/optional.py](../../../../packages/di-effect-compat/src/di_effect_compat/optional.py)
- [packages/di-effect-compat/src/di_effect_compat/pydantic.py](../../../../packages/di-effect-compat/src/di_effect_compat/pydantic.py)
- [packages/di-effect-compat/pyproject.toml](../../../../packages/di-effect-compat/pyproject.toml)
- [packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/core.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/core.py)
- [packages/di-effect-validators/pyproject.toml](../../../../packages/di-effect-validators/pyproject.toml)
- [packages/di-effect-validators/src/di_effect_validators/adapters.py](../../../../packages/di-effect-validators/src/di_effect_validators/adapters.py)
- [tests/unit/di_effect_compat/test_pydantic_compat.py](../../../../tests/unit/di_effect_compat/test_pydantic_compat.py)
- [scripts/sync/sync_package_metadata_policy.py](../../../../scripts/sync/sync_package_metadata_policy.py)
- [docs/planning/ecosystem/eco-001-ecosystem-plan.md](../../../../docs/planning/ecosystem/eco-001-ecosystem-plan.md)
- [docs/guides/reference/package-metadata-policy.md](../../../../docs/guides/reference/package-metadata-policy.md)

---

## Spec Delta

- None.

---

## Risks

- Low: optional dependency metadata must stay aligned with shared extras.

---

## Validation

- python -m pytest tests/unit/di_effect_compat/test_pydantic_compat.py --no-cov
- python -m pytest tests/unit/di_effect_validators/test_validators_adapters.py --no-cov

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

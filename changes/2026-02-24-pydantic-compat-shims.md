# Pydantic Compat Shims

## Date

2026-02-24

---

## Summary

- Added compat helpers for pydantic version detection and error normalization.
- Unified stdlib config loaders and validator adapters to use shared compat helpers.
- Added pydantic compat tests and documented shared extras.

---

## Impacted Modules

- packages/di-effect-compat/src/di_effect_compat/optional.py
- packages/di-effect-compat/src/di_effect_compat/pydantic.py
- packages/di-effect-compat/pyproject.toml
- packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/core.py
- packages/di-effect-validators/pyproject.toml
- packages/di-effect-validators/src/di_effect_validators/adapters.py
- tests/unit/di_effect_compat/test_pydantic_compat.py
- scripts/sync/sync_package_metadata_policy.py
- docs/ssot/planning/00/01_ECOSYSTEM_PLAN.md
- docs/ssot/guides/reference/07_PACKAGE_METADATA_POLICY.md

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

## Migration Notes

- None.

# Compat Optional Tests and Baseline Update

## Date

2026-02-24

---

## Summary

Added unit coverage for di_effect_compat optional helpers and documented OptionalProxy accessors.
Updated the pydoclint baseline to drop resolved violations. Aligned public API inventory skip list
with shared path scan defaults.

---

## Impacted Modules

- packages/di-effect-compat/src/di_effect_compat/optional.py
- tests/unit/di_effect_compat/test_optional.py
- rules/lint/baselines/pydoclint-baseline.json
- scripts/run/run_public_api_inventory.py

---

## Spec Delta

- No runtime API changes; test coverage and lint baselines updated.

---

## Risks

- Low; coverage changes only.

---

## Validation

- python -m pytest tests/unit/di_effect_compat/test_optional.py --no-cov

---

## Migration Notes

- None.

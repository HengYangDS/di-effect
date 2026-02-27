# Resource Resolver Tests

## Date

2026-02-27

---

## Summary

- Added unit coverage for resource resolver path handling and pack source normalization.
- Treat invalid pack source payloads as empty rather than raising.

---

## Impacted Modules

- packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py
- tests/unit/di_effect_stdlib/test_resources.py

---

## Spec Delta

- None.

---

## Risks

- Low; invalid pack sources now resolve to empty instead of raising.

---

## Validation

- python -m pytest tests/unit/di_effect_stdlib/test_resources.py -q --no-cov

---

## Migration Notes

- None.

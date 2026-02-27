# Resource Resolver Tests

## Date

2026-02-27

---

## Summary

- Added unit coverage for resource resolver path handling and audit fallback.

---

## Impacted Modules

- tests/unit/di_effect_stdlib/test_resources.py

---

## Spec Delta

- None.

---

## Risks

- Low; test-only changes.

---

## Validation

- python -m ruff check tests/unit/di_effect_stdlib/test_resources.py
- python -m scripts.run.run_tests --no-coverage --pytest-args
  tests/unit/di_effect_stdlib/test_resources.py

---

## Migration Notes

- None.

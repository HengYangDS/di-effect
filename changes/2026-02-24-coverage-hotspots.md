# Coverage Hotspots and Law Assertions

## Date

2026-02-24

---

## Summary

- Added tests to raise coverage for diagnostics and error context handling.
- Added tests for path scanning and law helpers.
- Covered failure branches for functor/monad laws and path-scan edge cases.

---

## Impacted Modules

- `tests/unit/di_effect_core/test_diagnostics.py`
- `tests/unit/di_effect_core/test_exceptions.py`
- `tests/unit/di_effect_stdlib/test_io_path_scan.py`
- `tests/unit/di_effect_test/test_laws.py`

---

## Spec Delta

- None.

---

## Risks

- Low: test-only changes.

---

## Validation

- `python -m scripts.run.run_tests --no-coverage --no-report --skip-registry-sync --`
  `tests/unit/di_effect_core/test_diagnostics.py` `tests/unit/di_effect_core/test_exceptions.py`
  `tests/unit/di_effect_stdlib/test_io_path_scan.py` `tests/unit/di_effect_test/test_laws.py`

---

## Migration Notes

- None.

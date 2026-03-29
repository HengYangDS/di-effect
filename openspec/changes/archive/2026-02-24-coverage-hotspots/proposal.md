---
id: CHG-20260224-coverage-hotspots
status: accepted
owner: unassigned
date: 2026-02-24
summary: Added tests to raise coverage for diagnostics and error context handling.
links:
  spec:
  decision:
ssot_refs: []
---

# Coverage Hotspots and Law Assertions

---

## Summary

- Added tests to raise coverage for diagnostics and error context handling.
- Added tests for path scanning and law helpers.
- Covered failure branches for functor/monad laws and path-scan edge cases.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [tests/unit/di_effect_core/test_diagnostics.py](../../../../tests/unit/di_effect_core/test_diagnostics.py)
- [tests/unit/di_effect_core/test_exceptions.py](../../../../tests/unit/di_effect_core/test_exceptions.py)
- [tests/unit/di_effect_stdlib/test_io_path_scan.py](../../../../tests/unit/di_effect_stdlib/test_io_path_scan.py)
- [tests/unit/di_effect_test/test_laws.py](../../../../tests/unit/di_effect_test/test_laws.py)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

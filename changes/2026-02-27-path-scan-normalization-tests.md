# Path Scan Normalization Tests

## Date

2026-02-27

---

## Summary

- Added unit coverage for path scan normalization and glob expansion helpers.

---

## Impacted Modules

- tests/unit/di_effect_stdlib/test_io_path_scan.py

---

## Spec Delta

- None.

---

## Risks

- Low; test-only changes.

---

## Validation

- python -m ruff check tests/unit/di_effect_stdlib/test_io_path_scan.py
- python -m scripts.run.run_tests --no-coverage --pytest-args
  tests/unit/di_effect_cli/test_doctor_format_command.py
  tests/unit/di_effect_stdlib/test_io_path_scan.py

---

## Migration Notes

- None.

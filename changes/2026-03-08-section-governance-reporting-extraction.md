# Section Governance Reporting Extraction

## Date

2026-03-08

---

## Summary

- Split reporting/trend and exception-matching logic out of
  `scripts/checks/check_section_governance.py` into:
  - `scripts/checks/section_governance_reporting.py`
  - `scripts/checks/section_governance_exceptions.py`
- Kept compatibility by aliasing legacy private helper names from the main
  checker module.
- Reduced `check_section_governance.py` from 1359 lines to 1193 lines.

---

## Impacted Modules

- `scripts/checks/check_section_governance.py`
- `scripts/checks/section_governance_reporting.py`
- `scripts/checks/section_governance_exceptions.py`
- `tests/unit/scripts/test_check_section_governance.py`

---

## Spec Delta

- Section governance checker now composes two extracted kernels:
  - Reporting/trend-baseline and atlas generation kernel.
  - Exception match kernel.
- Existing checker entrypoints and private helper signatures remain stable.

---

## Risks

- None.

---

## Validation

- `python -m ruff check`
  - `scripts/checks/check_section_governance.py`
  - `scripts/checks/section_governance_reporting.py`
  - `scripts/checks/section_governance_exceptions.py`
  - `tests/unit/scripts/test_check_section_governance.py`
  - `tests/unit/scripts/test_scaffold_section_headers.py`
  - `tests/unit/scripts/test_generate_governance_mapping.py`
- `pytest -q tests/unit/scripts/test_check_section_governance.py --no-cov`
- `pytest -q tests/unit/scripts/test_scaffold_section_headers.py --no-cov`
- `pytest -q tests/unit/scripts/test_generate_governance_mapping.py --no-cov`

---

## Migration Notes

- None.

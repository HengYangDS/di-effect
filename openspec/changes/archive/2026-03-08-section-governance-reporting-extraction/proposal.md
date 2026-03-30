---
id: CHG-20260308-section-governance-reporting-extraction
status: accepted
owner: unassigned
date: 2026-03-08
summary: Split reporting/trend and exception-matching logic out of `scripts/checks/check_section_governance.py` into:.
links:
  spec:
  decision:
ssot_refs: []
---

# Section Governance Reporting Extraction

---

## Summary

- Split reporting/trend and exception-matching logic out of
  `scripts/checks/check_section_governance.py` into:

  - [packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_reporting.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_reporting.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_exceptions.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_exceptions.py)

- Kept compatibility by aliasing prior private helper names from the main
  checker module.
- Reduced `check_section_governance.py` from 1359 lines to 1193 lines.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/checks/check_section_governance.py](../../../../scripts/checks/check_section_governance.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_reporting.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_reporting.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_exceptions.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_exceptions.py)
- [tests/unit/scripts/test_check_section_governance.py](../../../../tests/unit/scripts/test_check_section_governance.py)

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

  - [scripts/checks/check_section_governance.py](../../../../scripts/checks/check_section_governance.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_reporting.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_reporting.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_exceptions.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_exceptions.py)
  - [tests/unit/scripts/test_check_section_governance.py](../../../../tests/unit/scripts/test_check_section_governance.py)
  - [tests/unit/scripts/test_scaffold_section_headers.py](../../../../tests/unit/scripts/test_scaffold_section_headers.py)
  - [tests/unit/scripts/test_generate_governance_mapping.py](../../../../tests/unit/scripts/test_generate_governance_mapping.py)

- `pytest -q tests/unit/scripts/test_check_section_governance.py --no-cov`
- `pytest -q tests/unit/scripts/test_scaffold_section_headers.py --no-cov`
- `pytest -q tests/unit/scripts/test_generate_governance_mapping.py --no-cov`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

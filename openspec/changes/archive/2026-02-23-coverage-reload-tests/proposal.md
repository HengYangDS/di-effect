---
id: CHG-20260223-coverage-reload-tests
status: accepted
owner: unassigned
date: 2026-02-23
summary: Added reload-based coverage smoke tests for compat, core, and stdlib modules.
links:
  spec:
  decision:
ssot_refs: []
---

# Add Coverage Reload Tests

---

## Summary

- Added reload-based coverage smoke tests for compat, core, and stdlib modules.
- Expanded logging output tests to cover structlog fallback and rich handler branches.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [tests/unit/di_effect_compat/test_coverage_reload.py](../../../../tests/unit/di_effect_compat/test_coverage_reload.py)
- [tests/unit/di_effect_core/test_coverage_reload.py](../../../../tests/unit/di_effect_core/test_coverage_reload.py)
- [tests/unit/di_effect_stdlib/test_coverage_reload.py](../../../../tests/unit/di_effect_stdlib/test_coverage_reload.py)
- [tests/unit/di_effect_stdlib/test_logging_output.py](../../../../tests/unit/di_effect_stdlib/test_logging_output.py)

---

## Spec Delta

- None.

---

## Risks

- Reload tests may surface import-time side effects if module globals change.

---

## Validation

- `python -m pre_commit run --all-files`
- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

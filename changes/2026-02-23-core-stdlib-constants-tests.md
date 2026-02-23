# Add Core/Stdlib Constants Tests

## Date

2026-02-23

---

## Summary

- Added unit tests and reload coverage for core constants/types/pmap/parsing/outcomes and stdlib
  constants/typeguards.

---

## Impacted Modules

- `tests/unit/di_effect_core/test_constants.py`
- `tests/unit/di_effect_core/test_constants_pmap.py`
- `tests/unit/di_effect_core/test_diagnostics.py`
- `tests/unit/di_effect_core/test_parsing.py`
- `tests/unit/di_effect_core/test_pmap_utils.py`
- `tests/unit/di_effect_core/test_result.py`
- `tests/unit/di_effect_core/test_types.py`
- `tests/unit/di_effect_stdlib/test_logging_output.py`
- `tests/unit/di_effect_stdlib/test_typeguards_constants.py`

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- `python -m pre_commit run --all-files`
- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Migration Notes

- None.

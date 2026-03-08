# Add Test Runner Addopts Override

## Date

2026-02-23

---

## Summary

- Added `DI_EFFECT_TEST_ADDOPTS` to override pytest addopts in `run_tests`.
- Documented the new environment flag in the runbook.

---

## Impacted Modules

- `scripts/run/run_tests.py`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`

---

## Spec Delta

- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`

---

## Risks

- Setting `DI_EFFECT_TEST_ADDOPTS` overrides configured pytest addopts; set empty to disable.

---

## Validation

- Not run (not requested).

---

## Migration Notes

- None.

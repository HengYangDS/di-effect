---
id: CHG-20260223-test-runner-addopts
status: accepted
owner: unassigned
date: 2026-02-23
summary: Added `DI_EFFECT_TEST_ADDOPTS` to override pytest addopts in `run_tests`.
links:
  spec:
  decision:
ssot_refs: []
---

# Add Test Runner Addopts Override

---

## Summary

- Added `DI_EFFECT_TEST_ADDOPTS` to override pytest addopts in `run_tests`.
- Documented the new environment flag in the runbook.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_tests.py](../../../../scripts/run/run_tests.py)
- `docs/ssot/guides/reference/runbook-registry.md`

---

## Spec Delta

- `docs/ssot/guides/reference/runbook-registry.md`

---

## Risks

- Setting `DI_EFFECT_TEST_ADDOPTS` overrides configured pytest addopts; set empty to disable.

---

## Validation

- Not run (not requested).

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

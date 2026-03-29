---
id: CHG-20260227-doctor-scripts-tests
status: accepted
owner: unassigned
date: 2026-02-27
summary: Added doctor script helper tests for command selection and template defaults.
links:
  spec:
  decision:
ssot_refs: []
---

# Doctor Scripts Tests and Docs Formatting

---

## Summary

- Added doctor script helper tests for command selection and template defaults.
- Reformatted docs README entries to satisfy markdown format checks.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [tests/unit/di_effect_cli](../../../../tests/unit/di_effect_cli)
- [docs](../../../../docs)

---

## Spec Delta

- Change note only; no new spec documents.

---

## Risks

- Low; test coverage and doc formatting only.

---

## Validation

- python -m ruff check tests/unit/di_effect_cli/test_doctor_scripts.py
- python -m scripts.run.run_markdown_format docs/README.md docs/release/README.md
- python -m scripts.run.run_policy --mode scheduled
- python -m scripts.run.run_tests --no-coverage

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

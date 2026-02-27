# Doctor Scripts Tests and Docs Formatting

## Date

2026-02-27

---

## Summary

- Added doctor script helper tests for command selection and template defaults.
- Reformatted docs README entries to satisfy markdown format checks.

---

## Impacted Modules

- tests/unit/di_effect_cli
- docs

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

## Migration Notes

- None.

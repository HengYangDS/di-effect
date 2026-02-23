# Add Python Architecture Checks

## Date

2026-02-23

---

## Summary

Add Import Linter, Grimp, and Pyreverse tooling for architecture checks and diagrams.

---

## Impacted Modules

- specs/
- decisions/
- changes/
- scripts/
- .config/
- pyproject.toml

---

## Spec Delta

- `specs/0004-architecture-checks-python.md`
- `decisions/0004-architecture-checks-python.md`

---

## Risks

- Import contracts may require iteration to avoid false positives.

---

## Validation

- `python -m scripts.run.run_import_linter`
- `python -m scripts.run.run_pyreverse -- di_effect_core`
- `python -m scripts.run.run_grimp -- di_effect_core`

---

## Migration Notes

- None.

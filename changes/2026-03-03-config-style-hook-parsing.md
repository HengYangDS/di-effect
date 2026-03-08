# 2026-03-03 Config Style Hook Parsing

## Date

2026-03-03

---

## Summary

- Replaced substring-based pre-commit style checks with hook-aware parsing by `id` and `args`.
- Added explicit checks for required hooks:
  - `pretty-format-json`
  - `pretty-format-yaml`
  - `mixed-line-ending`
  - `end-of-file-fixer` when `final_newline = true`
- Reduced helper docstring verbosity to concise, lint-compliant summaries.


**From Tests:**



- Added `tests/unit/scripts/test_check_config_layout.py`.
- Covered inline/multiline args parsing and style-policy validation helpers.

---

## Impacted Modules

- None.

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- None.

---

## Migration Notes

- None.

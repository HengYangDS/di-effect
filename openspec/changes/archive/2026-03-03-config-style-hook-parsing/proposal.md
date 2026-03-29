---
id: CHG-20260303-config-style-hook-parsing
status: accepted
owner: unassigned
date: 2026-03-03
summary: Replaced substring-based pre-commit style checks with hook-aware parsing by `id` and `args`.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-03 Config Style Hook Parsing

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

## Why

- Rationale is captured in Summary and Spec Delta.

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

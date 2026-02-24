# Git Metadata Helpers Consolidation

## Date

2026-02-24

---

## Summary

- Centralized git branch/sha/dirty queries in `scripts/_shared/_git_utils.py`.
- Reused shared helpers from evidence logging and test runner metadata output.
- Standardized git subprocess decoding to UTF-8 with replace-on-error behavior.
- Consolidated git diff and ls-files helpers for CLI inventory and diff-based test selection.

---

## Impacted Modules

- `scripts/_shared/_git_utils.py`
- `scripts/_shared/_evidence.py`
- `scripts/run/run_tests.py`
- `scripts/_shared/_cli_inventory.py`
- `scripts/checks/check_cli_framework.py`
- `scripts/run/run_changed_tests.py`

---

## Spec Delta

- None.

---

## Risks

- Low: git metadata may still be unavailable when git is missing or returns errors.

---

## Validation

- `python -m scripts.run.run_policy`

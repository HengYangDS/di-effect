---
id: CHG-20260224-git-metadata-consolidation
status: accepted
owner: unassigned
date: 2026-02-24
summary: Centralized git branch/sha/dirty queries in `scripts/_shared/_git_utils.py`.
links:
  spec:
  decision:
ssot_refs: []
---

# Git Metadata Helpers Consolidation

---

## Summary

- Centralized git branch/sha/dirty queries in `scripts/_shared/_git_utils.py`.
- Standardized git subprocess decoding to UTF-8 with replace-on-error behavior.
- Consolidated git diff and ls-files helpers for CLI inventory and diff-based test selection.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `scripts/_shared/_git_utils.py`
- `scripts/_shared/_cli_inventory.py`
- [scripts/checks/check_cli_framework.py](../../../../scripts/checks/check_cli_framework.py)
- [scripts/run/run_changed_tests.py](../../../../scripts/run/run_changed_tests.py)

---

## Spec Delta

- None.

---

## Risks

- Low: git metadata may still be unavailable when git is missing or returns errors.

---

## Validation

- `python -m scripts.run.run_policy`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

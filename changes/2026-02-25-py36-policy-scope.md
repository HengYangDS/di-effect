# Policy Py36 Scope And CI Refresh

## Date

2026-02-25

---

## Summary

- Added path-scoped CLI support to the Python 3.6 compatibility gate.
- Scoped the policy py36 check to changed Python files under package src/examples/tests/scripts.
- Improved CLI inventory sentence parsing for decimal versions.
- Refreshed the runbook CLI inventory entry for the py36 gate.
- Added docs and architecture jobs to the GitHub Actions template.

---

## Impacted Modules

- scripts/checks/check_py36_compat.py
- scripts/run/run_policy.py
- scripts/\_shared/\_cli_inventory.py
- docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md
- .config/ci/github-actions.yml.template

---

## Spec Delta

- The py36 compatibility gate accepts optional path arguments for scoped runs.

---

## Notes

- Changed-only policy runs skip the py36 gate when no relevant Python files changed.
- CLI inventory now preserves version decimals like 3.6 in the purpose field.

---

## Risks

- Low; scoping may skip Python files outside the default package/examples/tests/scripts roots.

---

## Validation

- python -m scripts.run.run_policy --fast

---

## Migration Notes

- None.

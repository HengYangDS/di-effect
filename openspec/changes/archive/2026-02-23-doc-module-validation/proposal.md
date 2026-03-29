---
id: CHG-20260223-doc-module-validation
status: accepted
owner: unassigned
date: 2026-02-23
summary: Added a doc check to validate `python -m` commands that reference local modules in docs/examples.
links:
  spec:
  decision:
ssot_refs: []
---

# Doc Module Command Validation

---

## Summary

- Added a doc check to validate `python -m` commands that reference local modules in docs/examples.
- Corrected the CDC/PIT README to point at the existing fundamental PIT example module.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/checks/check_doc_modules.py](../../../../scripts/checks/check_doc_modules.py)
- [scripts/run/run_doc_checks.py](../../../../scripts/run/run_doc_checks.py)
- [scripts/run/run_doc_checks_fast.py](../../../../scripts/run/run_doc_checks_fast.py)
- [examples/cdc_and_pit/README.md](../../../../examples/cdc_and_pit/README.md)

---

## Spec Delta

- None.

---

## Risks

- Low: module validation is scoped to local prefixes with placeholder filtering.

---

## Validation

- python -m scripts.checks.check_doc_modules
- python -m pre_commit run --all-files
- python -m scripts.run.run_policy
- python -m scripts.run.run_tests

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

---
id: CHG-20260227-doctor-format-command-tests
status: accepted
owner: unassigned
date: 2026-02-27
summary: Added unit coverage for the doctor format command (JSON output, strict mode, and policy helpers).
links:
  spec:
  decision:
ssot_refs: []
---

# Doctor Format Command Tests

---

## Summary

- Added unit coverage for the doctor format command (JSON output, strict mode, and policy helpers).

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [tests/unit/di_effect_cli](../../../../tests/unit/di_effect_cli)

---

## Spec Delta

- Change note only; no new spec documents.

---

## Risks

- Low; test-only changes.

---

## Validation

- python -m ruff check tests/unit/di_effect_cli/test_doctor_format_command.py
- python -m scripts.run.run_tests --no-coverage --pytest-args
  tests/unit/di_effect_cli/test_doctor_format_command.py
  tests/unit/di_effect_stdlib/test_io_path_scan.py

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

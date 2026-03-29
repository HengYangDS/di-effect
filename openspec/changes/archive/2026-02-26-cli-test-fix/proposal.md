---
id: CHG-20260226-cli-test-fix
status: accepted
owner: unassigned
date: 2026-02-26
summary: Added a CLI format command test for no-repo-root default handling.
links:
  spec:
  decision:
ssot_refs: []
---

# CLI Test and Script Guard Fixes

---

## Summary

- Added a CLI format command test for no-repo-root default handling.
- Cleared the evidence log env in the JSON error reporting test to avoid runner overrides.
- Replaced the resource script location magic number with a named constant.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/checks/check_resource_script_locations.py](../../../../scripts/checks/check_resource_script_locations.py)
- [tests/unit/di_effect_cli/test_doctor_commands.py](../../../../tests/unit/di_effect_cli/test_doctor_commands.py)
- tests/unit/di_effect_cli/test_runtime.py

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- `python -m scripts.run.run_policy --evidence-tag 2026-02-26_resource_script_guard`
- `python -m scripts.run.run_tests --evidence-tag 2026-02-26_resource_script_guard`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

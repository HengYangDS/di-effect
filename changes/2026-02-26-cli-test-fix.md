# CLI Test and Script Guard Fixes

## Date

2026-02-26

---

## Summary

- Added a CLI format command test for no-repo-root default handling.
- Cleared the evidence log env in the JSON error reporting test to avoid runner overrides.
- Replaced the resource script location magic number with a named constant.

---

## Impacted Modules

- scripts/checks/check_resource_script_locations.py
- tests/unit/di_effect_cli/test_doctor_commands.py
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

## Migration Notes

- None.

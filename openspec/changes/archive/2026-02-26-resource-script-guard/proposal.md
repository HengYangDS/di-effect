---
id: CHG-20260226-resource-script-guard
status: accepted
owner: unassigned
date: 2026-02-26
summary: Added a resource script location check to enforce SQL/DDB scripts under resource packs.
links:
  spec:
  decision:
ssot_refs: []
---

# Resource Script Guard and Release Hub

---

## Summary

- Added a resource script location check to enforce SQL/DDB scripts under resource packs.
- Extended resource health and policy gates to include the location check.
- Added a release hub entrypoint and linked it from the docs index.
- Added the resource script location check to the SSOT runbook list.
- Expanded stdlib resource resolver unit coverage (empty path handling and entries payloads).
- Stabilized import smoke isolation and expanded CLI/runtime/config loader tests.
- Refreshed the docs toctree after adding release docs.
- Added the release hub to the Sphinx index navigation.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/checks/check_resource_script_locations.py](../../../../scripts/checks/check_resource_script_locations.py)
- [scripts/generate/resource_tool.py](../../../../scripts/generate/resource_tool.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [resources/README.md](../../../../resources/README.md)
- docs/release/README.md
- [docs/README.md](../../../../docs/README.md)
- [docs/index.rst](../../../../docs/index.rst)
- [docs/\_generated/all_docs.rst](../../../../docs/_generated/all_docs.rst)
- docs/ssot/guides/reference/runbook-registry.md
- [tests/unit/di_effect_stdlib/test_resources.py](../../../../tests/unit/di_effect_stdlib/test_resources.py)
- [tests/unit/di_effect_stdlib/test_config_extra.py](../../../../tests/unit/di_effect_stdlib/test_config_extra.py)
- [tests/unit/di_effect_core/test_import_smoke.py](../../../../tests/unit/di_effect_core/test_import_smoke.py)
- [tests/unit/di_effect_cli/test_cli.py](../../../../tests/unit/di_effect_cli/test_cli.py)
- [tests/unit/di_effect_cli/test_doctor_commands.py](../../../../tests/unit/di_effect_cli/test_doctor_commands.py)
- [tests/unit/di_effect_cli/test_doctor_plan_command.py](../../../../tests/unit/di_effect_cli/test_doctor_plan_command.py)
- tests/unit/di_effect_cli/test_output.py
- tests/unit/di_effect_cli/test_runtime.py

---

## Spec Delta

- None.

---

## Risks

- Policy gates will fail if SQL/DDB scripts live outside resource packs (except
  [tools/dbt](../../../../tools/dbt/)).

---

## Validation

- `python -m scripts.run.run_policy --evidence-tag 2026-02-26_resource_script_guard`
- `python -m scripts.run.run_tests --evidence-tag 2026-02-26_resource_script_guard`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Move SQL/DDB scripts into resources/packs and register them in pack manifests.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

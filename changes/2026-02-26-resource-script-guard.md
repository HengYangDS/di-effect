# Resource Script Guard and Release Hub

## Date

2026-02-26

---

## Summary

- Added a resource script location check to enforce SQL/DDB scripts under resource packs.
- Extended resource health and policy gates to include the location check.
- Added a release hub entrypoint and linked it from the docs index.
- Added the resource script location check to the SSOT runbook list.
- Expanded stdlib resource resolver unit coverage (empty path handling and entries payloads).
- Stabilized import smoke isolation and config fallback test patching.
- Refreshed the docs toctree after adding release docs.

---

## Impacted Modules

- scripts/checks/check_resource_script_locations.py
- scripts/generate/resource_tool.py
- scripts/run/run_policy.py
- resources/README.md
- docs/release/README.md
- docs/README.md
- docs/\_generated/all_docs.rst
- docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md
- tests/unit/di_effect_stdlib/test_resources.py
- tests/unit/di_effect_stdlib/test_config_extra.py
- tests/unit/di_effect_core/test_import_smoke.py

---

## Spec Delta

- None.

---

## Risks

- Policy gates will fail if SQL/DDB scripts live outside resource packs (except tools/dbt).

---

## Validation

- Not run (not requested).

---

## Migration Notes

- Move SQL/DDB scripts into resources/packs and register them in pack manifests.

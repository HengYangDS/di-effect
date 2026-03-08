# Sync Selection Trace Parity

## Date

2026-03-08

---

## Summary

- Added `selection_trace` emission for selected skill opportunity sync actions
  so skill/refactor sync pipelines expose symmetric decision evidence.
- Consolidated utility-score derivation in skill sync via a shared helper,
  removing repeated per-call utility parsing logic.
- Reused `telemetry.parse_float` in refactor sync utility parsing to reduce
  local parsing duplicates.

---

## Impacted Modules

- `packages/di-effect-tooling/src/di_effect_tooling/workflow/opportunity_decision.py`
- `scripts/maintenance/sync_skill_evolution_tasks.py`
- `scripts/maintenance/sync_refactor_opportunity_tasks.py`
- `tests/unit/di_effect_tooling/test_workflow_opportunity_decision.py`
- `tests/unit/scripts/test_sync_skill_evolution_tasks.py`

---

## Spec Delta

- Skill sync planned/action payloads now include:
  - `selection_trace` for selected opportunities
  - stable `utility_score` sourced through one utility-resolution path
- Refactor sync float parsing now delegates to shared telemetry parser.

---

## Risks

- None.

---

## Validation

- `python -m ruff check` (impacted scripts/tests)
- `python -m pytest --no-cov`
  - `tests/unit/scripts/test_sync_skill_evolution_tasks.py`
  - `tests/unit/scripts/test_sync_refactor_opportunity_tasks.py`
- `python -m scripts.run.run_policy --mode full`
- `DI_EFFECT_MODULE_LAYOUT_FULL=1 python scripts/checks/check_module_layout.py`

---

## Migration Notes

- None.

# IR Emission Always On

## Date

2026-02-27

---

## Summary

- IR emission is always on during pipeline compile and orchestration export.
- Removed DI_EFFECT_IR_MODE and the ir.mode envelope field.
- Updated IR execution architecture, execution plan, and runbook env notes.

---

## Impacted Modules

- `packages/di-effect-data/src/di_effect_data/ir/runtime.py`
- `packages/di-effect-data/src/di_effect_data/ir/constants.py`
- `packages/di-effect-data/src/di_effect_data/ir/envelope.py`
- `packages/di-effect-data/src/di_effect_data/pipeline/plan.py`
- `packages/di-effect-orchestration/src/di_effect_orchestration/export.py`
- `tests/unit/di_effect_data/test_ir.py`
- `tests/unit/di_effect_orchestration/test_export_helpers.py`
- `docs/ssot/planning/01/01_IR_EXECUTION_PLAN.md`
- `docs/ssot/guides/data-platform/17_IR_EXECUTION_ARCHITECTURE.md`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`

---

## Spec Delta

- IR emission is no longer gated by environment mode; failures raise RuntimeError.

---

## Risks

- Pipelines now fail when IR emission fails; ensure CAS root is writable.

---

## Validation

- python -m pytest tests/unit/di_effect_async/test_concurrency.py
  tests/unit/di_effect_core/injector/test_asyncio.py
  tests/unit/di_effect_core/injector/test_threading.py tests/unit/di_effect_core/test_di_facade.py
  tests/unit/di_effect_core/test_injector.py tests/unit/di_effect_core/test_scope.py
  tests/unit/di_effect_data/test_io_spec.py tests/unit/di_effect_data/test_ir.py
  tests/unit/di_effect_db/test_dolphindb.py
  tests/unit/di_effect_orchestration/test_export_helpers.py tests/unit/di_effect_perf/test_fusion.py
  -q --no-cov

---

## Migration Notes

- Remove DI_EFFECT_IR_MODE from deployments; use DI_EFFECT_IR_CAS_ROOT only.

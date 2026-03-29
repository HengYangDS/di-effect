---
id: CHG-20260227-ir-emission-always-on
status: accepted
owner: unassigned
date: 2026-02-27
summary: IR emission is always on during pipeline compile and orchestration export.
links:
  spec:
  decision:
ssot_refs: []
---

# IR Emission Always On

---

## Summary

- IR emission is always on during pipeline compile and orchestration export.
- Removed DI_EFFECT_IR_MODE and the ir.mode envelope field.
- Updated IR execution architecture, execution plan, and runbook env notes.
- Canonicalization now uses `to_dict()` when available to stabilize IR payloads.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-data/src/di_effect_data/ir/runtime.py](../../../../packages/di-effect-data/src/di_effect_data/ir/runtime.py)
- [packages/di-effect-data/src/di_effect_data/ir/constants.py](../../../../packages/di-effect-data/src/di_effect_data/ir/constants.py)
- [packages/di-effect-data/src/di_effect_data/ir/cas.py](../../../../packages/di-effect-data/src/di_effect_data/ir/cas.py)
- [packages/di-effect-data/src/di_effect_data/ir/envelope.py](../../../../packages/di-effect-data/src/di_effect_data/ir/envelope.py)
- [packages/di-effect-data/src/di_effect_data/ir/pipeline.py](../../../../packages/di-effect-data/src/di_effect_data/ir/pipeline.py)
- [packages/di-effect-data/src/di_effect_data/ir/query.py](../../../../packages/di-effect-data/src/di_effect_data/ir/query.py)
- [packages/di-effect-data/src/di_effect_data/pipeline/plan.py](../../../../packages/di-effect-data/src/di_effect_data/pipeline/plan.py)
- [packages/di-effect-orchestration/src/di_effect_orchestration/export.py](../../../../packages/di-effect-orchestration/src/di_effect_orchestration/export.py)
- [tests/unit/di_effect_data/test_ir.py](../../../../tests/unit/di_effect_data/test_ir.py)
- `tests/unit/di_effect_orchestration/test_export_helpers.py`
- [tests/unit/di_effect_orchestration/test_export_contract.py](../../../../tests/unit/di_effect_orchestration/test_export_contract.py)
- [tests/snapshots/unit/di_effect_orchestration/test_export_contract/export_payload_contract.json](../../../../tests/snapshots/unit/di_effect_orchestration/test_export_contract/export_payload_contract.json)
- [docs/planning/ir/ir-001-execution-plan.md](../../../../docs/planning/ir/ir-001-execution-plan.md)
- [docs/guides/data-platform/ir-execution-architecture.md](../../../../docs/guides/data-platform/ir-execution-architecture.md)
- [docs/guides/reference/runbook-registry.md](../../../../docs/guides/reference/runbook-registry.md)

---

## Spec Delta

- IR emission is no longer gated by environment mode; failures raise RuntimeError.
- Default CAS root moved to `var/artifacts/ir-cas` (override with `DI_EFFECT_IR_CAS_ROOT`).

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

- DI_EFFECT_SNAPSHOT_UPDATE=1 python -m pytest
  tests/unit/di_effect_orchestration/test_export_contract.py -q --no-cov

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Remove DI_EFFECT_IR_MODE from deployments; use DI_EFFECT_IR_CAS_ROOT only.
- Default CAS root is `var/artifacts/ir-cas`; override via `DI_EFFECT_IR_CAS_ROOT` if needed.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

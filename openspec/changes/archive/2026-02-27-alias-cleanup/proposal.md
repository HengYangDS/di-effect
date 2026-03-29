---
id: CHG-20260227-alias-cleanup
status: accepted
owner: unassigned
date: 2026-02-27
summary: Removed deprecated alias methods across core runtime and scope APIs.
links:
  spec:
  decision:
ssot_refs: []
---

# Alias Cleanup

---

## Summary

- Removed deprecated alias methods across core runtime and scope APIs.
- Dropped deprecated helper aliases in async/perf and DolphinDB connectors.
- Removed the deprecated matrix entrypoint and default test matrix flag.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-core/src/di_effect_core/runtime/di.py](../../../../packages/di-effect-core/src/di_effect_core/runtime/di.py)
- [packages/di-effect-core/src/di_effect_core/runtime/effect.py](../../../../packages/di-effect-core/src/di_effect_core/runtime/effect.py)
- [packages/di-effect-core/src/di_effect_core/scope/manager.py](../../../../packages/di-effect-core/src/di_effect_core/scope/manager.py)
- [packages/di-effect-core/src/di_effect_core/injector/services/scopes.py](../../../../packages/di-effect-core/src/di_effect_core/injector/services/scopes.py)
- [packages/di-effect-core/src/di_effect_core/injector/services/async_scopes.py](../../../../packages/di-effect-core/src/di_effect_core/injector/services/async_scopes.py)
- [packages/di-effect-async/src/di_effect_async/scopes.py](../../../../packages/di-effect-async/src/di_effect_async/scopes.py)
- [packages/di-effect-perf/src/di_effect_perf/optimization/fusion.py](../../../../packages/di-effect-perf/src/di_effect_perf/optimization/fusion.py)
- [packages/di-effect-db/src/di_effect_db/dolphindb/client.py](../../../../packages/di-effect-db/src/di_effect_db/dolphindb/client.py)
- [packages/di-effect-db/src/di_effect_db/dolphindb/pool.py](../../../../packages/di-effect-db/src/di_effect_db/dolphindb/pool.py)
- [scripts/run/run_matrix_tests.py](../../../../scripts/run/run_matrix_tests.py)

---

## Spec Delta

- Removed `di.value` and `DiContext.value`; use `di.pure` instead.
- Removed `di.bind`; use `di.use`.
- Removed `Effect.bind`; `zip` and `__rshift__` now use `flat_map` directly.
- Removed `tenant_scope`, `enter_session_scope`, and `enter_tenant_scope` aliases; use
  `session_scope`/`enter_session`.

- Removed `http_source`; use `api_source`.
- Removed `fuse_maps_async`; use `fuse_maps_sync`.
- Renamed DolphinDB `dolphindb_module` overrides to `module`.
- Dropped the deprecated matrix entrypoint and the default test matrix flag.

---

## Risks

- Callers depending on removed aliases or the deprecated matrix entrypoint must update imports.

---

## Validation

```bash
python -m pytest \
  tests/unit/di_effect_core/test_di_facade.py \
  tests/unit/di_effect_core/test_injector.py \
  tests/unit/di_effect_core/test_scope.py \
  tests/unit/di_effect_core/injector/test_asyncio.py \
  tests/unit/di_effect_core/injector/test_threading.py \
  tests/unit/di_effect_async/test_concurrency.py \
  tests/unit/di_effect_perf/test_fusion.py \
  tests/unit/di_effect_db/test_dolphindb.py \
  tests/unit/di_effect_data/test_io_spec.py \
  -q --no-cov
```

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Replace `di.value`/`DiContext.value` -> `di.pure`, `di.bind` -> `di.use`, and `Effect.bind` ->
  `flat_map`.

- Replace `tenant_scope`/`enter_session_scope`/`enter_tenant_scope` ->
  `session_scope`/`enter_session`.

- Replace `http_source` -> `api_source`, `fuse_maps_async` -> `fuse_maps_sync`.
- Replace `dolphindb_module` -> `module` in DolphinDB helper calls.
- Use `python -m scripts.run.run_matrix_tests`; the matrix flag has been removed.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

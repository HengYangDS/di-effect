---
id: CHG-20260224-sql-builder-refactor
status: accepted
owner: unassigned
date: 2026-02-24
summary: Expanded `di_effect_db.sql_builder` with literal SELECT support, WHERE clause helpers, and literal value expressions for insert/replace.
links:
  spec:
  decision:
ssot_refs: []
---

# SQL Builder Refactor

---

## Summary

- Expanded `di_effect_db.sql_builder` with literal SELECT support, WHERE clause helpers, and literal
  value expressions for insert/replace.

- Added `di_effect_db.sql_keys`, `di_effect_db.sqlite_pragmas`, and `di_effect_data.metadata_keys`
  to centralize SQL/DolphinDB metadata with `resource.uri`-based script resolution.

- Refactored checkpoint/event stores, dataeng connectors, and Airflow ops cleanup to use builder-
  backed SQL assembly.

- Replaced hard-coded SQL/script path literals in tests/examples with builders and script helpers.
- Externalized the Airflow container cleanup script and moved container-side SQL to SQLAlchemy Core.
- Added `di-effect-db` as an internal dependency for data/event packages to centralize SQL helpers.
- Removed remaining hard-coded SQL/DolphinDB metadata keys in Airflow tooling and tests.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-db/src/di_effect_db/sql_builder.py](../../../../packages/di-effect-db/src/di_effect_db/sql_builder.py)
- [packages/di-effect-db/src/di_effect_db/sql_keys.py](../../../../packages/di-effect-db/src/di_effect_db/sql_keys.py)
- [packages/di-effect-db/src/di_effect_db/sqlite_pragmas.py](../../../../packages/di-effect-db/src/di_effect_db/sqlite_pragmas.py)
- [packages/di-effect-db/src/di_effect_db/sql.py](../../../../packages/di-effect-db/src/di_effect_db/sql.py)
- [packages/di-effect-data/src/di_effect_data/checkpoints.py](../../../../packages/di-effect-data/src/di_effect_data/checkpoints.py)
- [packages/di-effect-data/src/di_effect_data/io_spec/dolphindb.py](../../../../packages/di-effect-data/src/di_effect_data/io_spec/dolphindb.py)
- [packages/di-effect-data/src/di_effect_data/metadata_keys.py](../../../../packages/di-effect-data/src/di_effect_data/metadata_keys.py)
- [packages/di-effect-data/src/di_effect_data/metadata_policy/steps.py](../../../../packages/di-effect-data/src/di_effect_data/metadata_policy/steps.py)
- [packages/di-effect-data/src/di_effect_data/pipeline/steps.py](../../../../packages/di-effect-data/src/di_effect_data/pipeline/steps.py)
- [packages/di-effect-data/pyproject.toml](../../../../packages/di-effect-data/pyproject.toml)
- [packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/dolphindb.py](../../../../packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/dolphindb.py)
- [packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/duckdb.py](../../../../packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/duckdb.py)
- [packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/rdbms.py](../../../../packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/rdbms.py)
- [packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/registry.py](../../../../packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/registry.py)
- [packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/base.py](../../../../packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/base.py)
- [packages/di-effect-events/src/di_effect_events/adapters.py](../../../../packages/di-effect-events/src/di_effect_events/adapters.py)
- [packages/di-effect-events/pyproject.toml](../../../../packages/di-effect-events/pyproject.toml)
- [packages/di-effect-perf/src/di_effect_perf/caching/memory.py](../../../../packages/di-effect-perf/src/di_effect_perf/caching/memory.py)
- [examples/cdc_and_pit/\_cdc_to_pit/pipeline.py](../../../../examples/cdc_and_pit/_cdc_to_pit/pipeline.py)
- [examples/data_ingestion/\_dolphindb_timeseries/pipeline.py](../../../../examples/data_ingestion/_dolphindb_timeseries/pipeline.py)
- [examples/data_ingestion/\_rdbms_connector/pipeline.py](../../../../examples/data_ingestion/_rdbms_connector/pipeline.py)
- [examples/data_fusion/\_multi_source_fusion/pipeline.py](../../../../examples/data_fusion/_multi_source_fusion/pipeline.py)
- [examples/data_fusion/\_multi_source_pit/pipeline.py](../../../../examples/data_fusion/_multi_source_pit/pipeline.py)
- [examples/foundations/\_factory/services.py](../../../../examples/foundations/_factory/services.py)
- [examples/foundations/\_injector_providers/services.py](../../../../examples/foundations/_injector_providers/services.py)
- [examples/foundations/computation_basics.py](../../../../examples/foundations/computation_basics.py)
- [examples/foundations/injector_async.py](../../../../examples/foundations/injector_async.py)
- [examples/foundations/injector_basics.py](../../../../examples/foundations/injector_basics.py)
- [examples/foundations/injector_dependencies.py](../../../../examples/foundations/injector_dependencies.py)
- [examples/foundations/markers_advanced.py](../../../../examples/foundations/markers_advanced.py)
- [examples/quant_scenarios/\_daily_factor_pipeline/constants.py](../../../../examples/quant_scenarios/_daily_factor_pipeline/constants.py)
- [examples/quant_scenarios/\_daily_factor_pipeline/\_airflow/pipeline.py](../../../../examples/quant_scenarios/_daily_factor_pipeline/_airflow/pipeline.py)
- [examples/quant_scenarios/\_daily_factor_pipeline/\_pipeline/pipelines.py](../../../../examples/quant_scenarios/_daily_factor_pipeline/_pipeline/pipelines.py)
- [examples/quant_scenarios/\_daily_factor_pipeline/\_pipeline/sources.py](../../../../examples/quant_scenarios/_daily_factor_pipeline/_pipeline/sources.py)
- [scripts/ops/airflow_ops.py](../../../../scripts/ops/airflow_ops.py)
- [scripts/ops/\_airflow_cleanup_container.py](../../../../scripts/ops/_airflow_cleanup_container.py)
- [tests/integration/examples/test_examples_smoke.py](../../../../tests/integration/examples/test_examples_smoke.py)
- [tests/unit/di_effect_data/test_io_spec.py](../../../../tests/unit/di_effect_data/test_io_spec.py)
- [tests/unit/di_effect_data/test_metadata.py](../../../../tests/unit/di_effect_data/test_metadata.py)
- [tests/unit/di_effect_data/test_pipeline.py](../../../../tests/unit/di_effect_data/test_pipeline.py)
- [tests/unit/di_effect_data/test_script_registry.py](../../../../tests/unit/di_effect_data/test_script_registry.py)
- [tests/unit/di_effect_dataeng/test_io_connectors.py](../../../../tests/unit/di_effect_dataeng/test_io_connectors.py)
- [tests/unit/di_effect_db/test_adbc.py](../../../../tests/unit/di_effect_db/test_adbc.py)
- [tests/unit/di_effect_db/test_connectors.py](../../../../tests/unit/di_effect_db/test_connectors.py)
- [tests/unit/di_effect_db/test_dolphindb.py](../../../../tests/unit/di_effect_db/test_dolphindb.py)
- [tests/unit/di_effect_db/test_sql.py](../../../../tests/unit/di_effect_db/test_sql.py)
- [tests/unit/di_effect_db/test_sql_builder.py](../../../../tests/unit/di_effect_db/test_sql_builder.py)
- [tests/unit/di_effect_events/test_event_adapters.py](../../../../tests/unit/di_effect_events/test_event_adapters.py)
- [tools/airflow/dags/hot_path_reconcile_dag.py](../../../../tools/airflow/dags/hot_path_reconcile_dag.py)
- `tests/unit/di_effect_dataeng/test_io_connector_test_support.py`

---

## Spec Delta

- None.

---

## Risks

- Identifier normalization now rejects invalid table/column names provided at runtime.
- Resource URIs must resolve via the pack registry and lock; missing entries break execution.
- Literal value expressions in insert/replace builders must be trusted SQL fragments.
- Airflow container cleanup now depends on `DI_EFFECT_AIRFLOW_PAYLOAD` being set when invoked.

---

## Validation

- `python -m pre_commit run --all-files`
- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Ensure table/column identifiers are valid (`[A-Za-z_][A-Za-z0-9_]*(.[A-Za-z_][A-Za-z0-9_]*)*`).
- Use `resource.uri` (res://) with resource packs instead of constructing script paths.
- Use `quote_identifiers=True` when emitting SQL for quoted identifiers.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.

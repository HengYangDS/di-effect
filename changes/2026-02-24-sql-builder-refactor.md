# SQL Builder Refactor

## Date

2026-02-24

---

## Summary

- Added `di_effect_db.sql_builder` for safe SQL construction (identifiers, placeholders, optional
  quoting).
- Refactored SQL assembly in dataeng connectors and examples to use shared builders.
- Reduced inline SQL strings for SQLite/MySQL/DuckDB operations and SQL path generation.

---

## Impacted Modules

- `packages/di-effect-db/src/di_effect_db/sql_builder.py`
- `packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/duckdb.py`
- `packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/rdbms.py`
- `examples/cdc_and_pit/_cdc_to_pit/io.py`
- `examples/cdc_and_pit/_cdc_to_pit/pipeline.py`
- `examples/data_fusion/_multi_source_fusion/pipeline.py`
- `examples/data_fusion/_multi_source_fusion/sources.py`
- `examples/data_fusion/_multi_source_pit/pipeline.py`
- `examples/data_fusion/_multi_source_pit/sources.py`
- `examples/data_ingestion/_rdbms_connector/pipeline.py`
- `examples/data_ingestion/_rdbms_connector/sqlite.py`
- `examples/quant_scenarios/_daily_factor_pipeline/mysql.py`
- `examples/quant_scenarios/_fundamental_pit/sqlite.py`
- `examples/quant_scenarios/_minute_bars/sqlite.py`
- `examples/cdc_and_pit/_cdc_to_pit/sqlite.py`

---

## Spec Delta

- None.

---

## Risks

- Identifier normalization now rejects invalid table/column names provided at runtime.

---

## Validation

- Not run (not requested).

---

## Migration Notes

- Ensure table/column identifiers are valid (`[A-Za-z_][A-Za-z0-9_]*(.[A-Za-z_][A-Za-z0-9_]*)*`).
- Use `quote_identifiers=True` when emitting SQL for quoted identifiers.

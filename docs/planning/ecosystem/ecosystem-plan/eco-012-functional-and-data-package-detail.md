# Functional and Data Package Detail

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](../eco-001-ecosystem-plan.md)

Package: di-effect-fp

- IO/State/Reader/Writer wrappers compiled to core Effect.
- Law checks for adapter correctness (associativity, identity).

Package: di-effect-data

- Pipeline DSL for data workflows; Reader adapters come from di-effect-fp.
- DSL sugar for `extract_step`, `load_step`, `sql_step`, `dolphindb_step` with metadata policy
  registry.

- Serialization hooks; validation integrates via di-effect-validators.

Package: di-effect-dataframe

- Pandas/Polars/Arrow integration, zero-copy processing, CSV/Parquet/Feather IO.

Package: di-effect-dataeng

- ETL workflows, data quality checks, BI integration, time-series systems.
- Platform IO connectors (RDBMS/Redis/object store) for data-platform pipelines.

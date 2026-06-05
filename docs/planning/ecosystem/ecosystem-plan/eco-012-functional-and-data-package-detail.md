---
Status: stable
Date: 2026-04-14
---

# Functional and Data Package Detail

- **Status**: Archived
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

Package: di-effect-core (computation)

- IO/State/Reader/Writer wrappers live under `di_effect_core.computation`.
- Law checks validate core computation algebra correctness (associativity, identity).

Package: di-effect-data

- Pipeline DSL for data workflows; Reader-style composition now comes from
  `di_effect_core.computation`.
- DSL sugar for `extract_step`, `load_step`, `sql_step`, `dolphindb_step` with metadata policy
  registry.
- Serialization hooks; validation integrates via core validation primitives and stdlib adapters.
- Canonical host for Pandas/Polars/Arrow helpers, CSV/Parquet/Feather IO, fsspec, Delta Lake, ETL
  workflows, data quality checks, BI integration, time-series systems, and platform IO connectors.

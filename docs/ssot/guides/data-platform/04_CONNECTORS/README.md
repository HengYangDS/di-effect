# Data Platform - Connectors and IO

- **Status**: Active
- **Last Updated**: 2026-02-12
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

This section is split into smaller documents.

## Index

- **Index**: [../README.md](../README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)

______________________________________________________________________

## Sections

- [01_DISTRIBUTED_COMPUTE.md](01_DISTRIBUTED_COMPUTE.md) - compute integrations, distributed execution, retry
- [02_SCHEMA_CHECKPOINT.md](02_SCHEMA_CHECKPOINT.md) - schema alignment, resource isolation, checkpoint/replay, failover, consistency checks
- [03_SQL_DOLPHINDB.md](03_SQL_DOLPHINDB.md) - SQL-first extraction and DolphinDB in-db transforms
- [04_SOURCE_RESILIENCE_CHEATSHEET.md](04_SOURCE_RESILIENCE_CHEATSHEET.md) - one-page source failover guide
- [05_FUSION_ACCEPTANCE_CASES.md](05_FUSION_ACCEPTANCE_CASES.md) - minimal acceptance cases for multi-source fusion
- [06_MULTI_SINK_POC.md](06_MULTI_SINK_POC.md) - multi-sink fan-out PoC and evidence
- [07_DB_OBJECT_STORE_POC.md](07_DB_OBJECT_STORE_POC.md) - DB \<-> object store ETL PoC and evidence
- [08_REDIS_SNAPSHOT_POC.md](08_REDIS_SNAPSHOT_POC.md) - Redis snapshot -> file PoC and evidence
- [09_RDBMS_DOLPHINDB_POC.md](09_RDBMS_DOLPHINDB_POC.md) - RDBMS -> DolphinDB + CSV PoC (MySQL-style) and evidence
- [10_MULTI_SOURCE_FUSION_POC.md](10_MULTI_SOURCE_FUSION_POC.md) - Multi-source fusion (RDBMS + CSV) PoC and evidence
- [11_QUANT_DAILY_E2E.md](11_QUANT_DAILY_E2E.md) - Quant daily E2E (MySQL -> CDC/PIT -> DolphinDB factor -> CSV)
- [12_MEMMAP_POC.md](12_MEMMAP_POC.md) - Memmap IO PoC (NumPy memmap source/sink)
- [13_A_SHARE_MIDLOW_FREQ_POC.md](13_A_SHARE_MIDLOW_FREQ_POC.md) - A-share mid/low frequency quant scenario
- [14_CSV_OPTIONS.md](14_CSV_OPTIONS.md) - CSVOptions SSOT and engine mapping

______________________________________________________________________

## Selection Notes

- Cache/checkpoint store selection (Redis vs Dragonfly):
  [12_INTEGRATION_RECOMMENDATIONS.md#redis-vs-dragonfly-cache-and-checkpoint-stores](../12_INTEGRATION_RECOMMENDATIONS.md#redis-vs-dragonfly-cache-and-checkpoint-stores)
- DolphinDB evidence bundle contents:
  [03_SQL_DOLPHINDB.md#dolphindb-ecosystem-constraints-ssot](03_SQL_DOLPHINDB.md#dolphindb-ecosystem-constraints-ssot)

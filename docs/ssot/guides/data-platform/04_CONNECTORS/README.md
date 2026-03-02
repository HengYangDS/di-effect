# Data Platform - Connectors and IO

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)

This section is split into smaller documents.

## Index

- **Index**: [Data Platform Guide](../README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)

---

## Sections

- [Data Platform - Connectors and IO - Distributed Compute](01_DISTRIBUTED_COMPUTE.md) - compute
  integrations, distributed
  execution, retry
- [Data Platform - Connectors and IO - Schema and Checkpoint](02_SCHEMA_CHECKPOINT.md) - schema
  alignment, resource isolation,
  checkpoint/replay, failover, consistency checks
- [Data Platform - Connectors and IO - SQL and DolphinDB](03_SQL_DOLPHINDB.md) - SQL-first
  extraction and DolphinDB in-db transforms
- [Data Platform - Source Resilience Cheatsheet](04_SOURCE_RESILIENCE_CHEATSHEET.md) - one-page
  source
  failover guide
- [Data Platform - Fusion Acceptance Use Cases (Minimal)](05_FUSION_ACCEPTANCE_CASES.md) - minimal
  acceptance cases for
  multi-source fusion
- [Data Platform - Multi-Sink Fan-Out PoC](06_MULTI_SINK_POC.md) - multi-sink fan-out PoC and
  evidence
- [Data Platform - DB and Object Store PoC](07_DB_OBJECT_STORE_POC.md) - DB \<-> object store ETL
  PoC and evidence
- [Data Platform - Redis Snapshot PoC](08_REDIS_SNAPSHOT_POC.md) - Redis snapshot -> file PoC and
  evidence
- [Data Platform - RDBMS to DolphinDB PoC](09_RDBMS_DOLPHINDB_POC.md) - RDBMS -> DolphinDB + CSV PoC
  (MySQL-style) and evidence
- [Data Platform - Multi-Source Fusion PoC](10_MULTI_SOURCE_FUSION_POC.md) - Multi-source fusion
  (RDBMS + CSV)
  PoC and evidence
- [Data Platform - Quant Daily E2E](11_QUANT_DAILY_E2E.md) - Quant daily E2E (MySQL -> CDC/PIT ->
  DolphinDB
  factor -> CSV)
- [Data Platform - Memmap IO PoC](12_MEMMAP_POC.md) - Memmap IO PoC (NumPy memmap source/sink)
- [Data Platform - Connectors and IO - A-Share Mid/Low-Frequency Quant
  Scenario](13_A_SHARE_MIDLOW_FREQ_POC.md) - A-share mid/low frequency quant
  scenario
- [CSV Options and Dialect Model](14_CSV_OPTIONS.md) - CSVOptions SSOT and engine mapping

---

## Selection Notes

- Cache/checkpoint store selection (Redis vs Dragonfly):
  [Data Platform - Integration
  Recommendations](../12_INTEGRATION_RECOMMENDATIONS.md#redis-vs-dragonfly-cache-and-checkpoint-stores)
- DolphinDB evidence bundle contents:
  [DolphinDB Ecosystem Constraints
  (SSOT)](03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/09_DOLPHINDB_ECOSYSTEM_CONSTRAINTS_SSOT.md)

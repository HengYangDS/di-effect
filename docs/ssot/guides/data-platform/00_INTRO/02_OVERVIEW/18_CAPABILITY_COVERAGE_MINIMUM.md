# Capability Coverage (Minimum)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_OVERVIEW.md](../02_OVERVIEW.md)

> **Goal**: Confirm platform completeness without over-designing details.

| Capability                   | Where covered                                   | Boundary |
| ---------------------------- | ----------------------------------------------- | -------- |
| Ingestion and IO             | 04_CONNECTORS/                                  | adapters |
| Orchestration + runtime      | 01_DSL.md + 03_ADAPTERS.md                      | adapters |
| PIT/CDC/backfill             | 05_PIT_CDC/ + 07_OPERATIONS/                    | adapters |
| Governance/lineage/quality   | 06_GOVERNANCE_OBSERVABILITY.md + 90_APPENDIX.md | policy   |
| BI/semantic consumption      | 08_BI_CONSUMPTION.md                            | adapters |
| Data contracts + schema      | 02_METADATA_POLICY.md + 02_SCHEMA_CHECKPOINT.md | policy   |
| Streaming ingestion (Kafka)  | 09_STREAMING_REALTIME.md                        | adapters |
| Feature store + ML pipelines | 10_FEATURE_STORE_ML.md                          | adapters |
| Data APIs + sharing          | 11_DATA_APIS_SHARING.md                         | adapters |

---

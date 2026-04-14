---
Status: stable
Date: 2026-04-14
---

# Extension Panorama (Full Ecosystem)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](../eco-001-ecosystem-plan.md)

The extension landscape includes 27 packages grouped by tier, plus internal tooling.

## Progress Snapshot (2026-01-31)

> **Section Goal**: Provide a clear delivery snapshot for tiers and packages.

Status legend: **Implemented** (code + tests), **Partial** (tier has at least one delivered
package), **Planned** (not delivered).

### Foundation Coverage

| Package          | Role               | Status      | Notes                    |
| ---------------- | ------------------ | ----------- | ------------------------ |
| di-effect-compat | Compatibility base | Implemented | Backports + map_backend  |
| di-effect-stdlib | Utilities          | Implemented | Config, logging, casting |

#### Tier Summary

| Tier    | Scope                | Status      | Evidence                                                                                            |
| ------- | -------------------- | ----------- | --------------------------------------------------------------------------------------------------- |
| Tier 1  | Core runtime         | Implemented | di-effect-core                                                                                      |
| Tier 2  | Domain extensions    | Implemented | di-effect-core (collections.fp), di-effect-data, di-effect-core (dissolved), di-effect-core (runtime.async_), di-effect-test, di-effect-stdlib (validators) |
| Tier 3  | Integrations         | Implemented | web/db/cloud/stream adapters                                                                        |
| Tier 4  | Advanced extensions  | Implemented | observability + distributed/dataframe/reactive/events/saga                                          |
| Tier 5  | Enterprise scenarios | Implemented | di-effect-orchestration + dataeng/governance/ai/api                                                 |
| Tooling | Internal automation  | Implemented | di-effect-tooling                                                                                   |

### Tooling (Internal)

| Package           | Dependencies         | Responsibility            | Core Value                | Status      |
| ----------------- | -------------------- | ------------------------- | ------------------------- | ----------- |
| di-effect-tooling | core, compat, stdlib | Repo tooling + automation | CLI runtime + MCP helpers | Implemented |

### Tier 1: Core

| Package        | Dependencies                                                                                               | Responsibility             | Status      |
| -------------- | ---------------------------------------------------------------------------------------------------------- | -------------------------- | ----------- |
| di-effect-core | compat (attrs via compat), pyrsistent, pluggy, lazy-object-proxy, typing-extensions, packaging, cachetools | Core runtime + Effect + DI | Implemented |

### Tier 2: Domain Extensions

| Package                 | Dependencies                  | Responsibility        | Core Value                             | Status      |
| ----------------------- | ----------------------------- | --------------------- | -------------------------------------- | ----------- |
| di-effect-core (collections.fp)            | core, compat                  | FP adapters           | IO/State/Reader/Writer wrappers + laws | Implemented |
| di-effect-data          | core, compat, stdlib, db      | Data pipeline DSL     | Pipeline DSL + Reader adapters         | Implemented |
| di-effect-stdlib (validators)    | core, compat                  | Validation adapters   | Minimal validation reports + adapters  | Implemented |
| di-effect-core (dissolved)          | core, compat, stdlib          | Performance analysis  | Graph stats + caching                  | Implemented |
| di-effect-core (runtime.async_)         | core, compat                  | Async enhancements    | Async scope + concurrency              | Implemented |
| di-effect-test          | core                          | Testing utilities     | Mock injection + fixtures              | Implemented |
| di-effect-cli           | core, compat, stdlib, tooling | CLI helpers           | Rich/typer/tqdm adapters               | Implemented |
| di-effect-stdlib (text)          | core                          | Text helpers          | inflection/humanize adapters           | Implemented |
| di-effect-security      | core, compat                  | Security helpers      | bcrypt/pyjwt/crypto adapters           | Implemented |
| di-effect-stdlib (serialization) | core, compat                  | Serialization helpers | orjson/msgpack adapters                | Implemented |
| di-effect-stdlib (sys_)        | core                          | System helpers        | filelock adapter                       | Implemented |
| di-effect-stdlib (collections.bidict)   | core                          | Collection helpers    | bidict adapter                         | Implemented |

### Tier 3: Integrations

| Package          | Dependencies         | Responsibility        | Core Value                                                                           | Status      |
| ---------------- | -------------------- | --------------------- | ------------------------------------------------------------------------------------ | ----------- |
| di-effect-core (runtime.invocation.web)    | core, compat, stdlib | Web integration       | Request scope + context builders + framework adapters                                | Implemented |
| di-effect-db     | core, compat, stdlib | DB integration        | Session scope + transaction + Postgres/MySQL/MSSQL/DolphinDB/Redis/DuckDB connectors | Implemented |
| di-effect-cloud  | core, compat         | Cloud SDK integration | Env credentials + boto3 session/client/resource helpers                              | Implemented |
| di-effect-orchestration (streaming) | core, compat, stdlib | Messaging             | Message scope + context builders + Kafka/RabbitMQ adapters                           | Implemented |

### Tier 4: Advanced Extensions

| Package                 | Dependencies         | Responsibility      | Core Value                                                  | Status      |
| ----------------------- | -------------------- | ------------------- | ----------------------------------------------------------- | ----------- |
| di-effect-data (distributed)   | core                 | Distributed compute | Dask/Ray client + runtime helpers                           | Implemented |
| di-effect-data (dataframe)     | core                 | Modern data stack   | Pandas/Polars/Arrow helpers + CSV/Parquet/Feather IO        | Implemented |
| di-effect-orchestration (reactive)      | core                 | Reactive streams    | Observable adapters + backpressure                          | Implemented |
| di-effect-observability | core, stdlib, compat | Observability       | OTel + Prometheus + structlog                               | Implemented |
| di-effect-orchestration (events)        | core, compat, db     | Event driven        | Event envelopes + in-memory store + Kafka/Postgres adapters | Implemented |
| di-effect-orchestration (saga)          | core, compat         | Saga orchestration  | Saga execution + compensation                               | Implemented |

### Tier 5: Enterprise Scenarios

| Package                 | Dependencies                             | Responsibility       | Core Value                                             | Status      |
| ----------------------- | ---------------------------------------- | -------------------- | ------------------------------------------------------ | ----------- |
| di-effect-orchestration | core, compat, data                       | Workflow engines     | Airflow/Dagster/Prefect                                | Implemented |
| di-effect-data (dataeng)       | core, compat, data, db, cloud, dataframe | Data engineering     | ETL/Quality/BI + platform IO connectors                | Implemented |
| di-effect-governance    | core, compat                             | Data governance      | Lineage/catalog/metrics + DataHub/OpenLineage adapters | Implemented |
| di-effect-ai            | core, compat                             | AI agent integration | LangChain/LlamaIndex/MCP                               | Implemented |
| di-effect-core (runtime.invocation.api)           | core, compat                             | API service          | gRPC/MCP integration                                   | Implemented |

#### Platform Verticals (Future Optional)

The data-platform guide introduces finer-grained verticals (io/sql/quality/catalog/lineage/otel).
For now, these map to existing packages (dataeng/governance/observability). Split them out only when
the adapter surface justifies separate packages.

### Enterprise Readiness and Infinite Potential

- Stable core contracts enable long-term extension across domains.
- Multi-tenant scope and observability hooks support compliance and audit.
- Tiered packages allow staged adoption in regulated environments.
- The extension topology supports growth into governance, AI, and orchestration.

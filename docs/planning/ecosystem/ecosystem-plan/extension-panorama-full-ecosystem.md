---
Status: stable
Date: 2026-04-14
---

# Extension Panorama (Full Ecosystem)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

The extension landscape includes 27 packages grouped by tier, plus internal tooling.

## Progress Snapshot (2026-01-31)

> **Section Goal**: Provide a clear delivery snapshot for tiers and packages.

Status legend: **Implemented** (code + tests), **Partial** (tier has at least one delivered
package), **Planned** (not delivered).

### Foundation Coverage

| Package              | Role               | Status      | Notes                                               |
| -------------------- | ------------------ | ----------- | --------------------------------------------------- |
| di-effect-foundation | Compatibility base | Implemented | Backports + map_backend                             |
| di-effect-stdlib     | Utilities          | Implemented | Config, logging, casting, text, validation adapters |

#### Tier Summary

| Tier    | Scope                | Status      | Evidence                                                          |
| ------- | -------------------- | ----------- | ----------------------------------------------------------------- |
| Tier 1  | Core runtime         | Implemented | di-effect-core                                                    |
| Tier 2  | Domain extensions    | Implemented | di-effect-data, di-effect-test, di-effect-cli, di-effect-security |
| Tier 3  | Integrations         | Implemented | shared invocation, provider, and messaging adapters               |
| Tier 4  | Advanced extensions  | Implemented | observability + distributed/dataframe/reactive/events/saga        |
| Tier 5  | Enterprise scenarios | Implemented | di-effect-orchestration + dataeng/governance/ai/api               |
| Tooling | Internal automation  | Implemented | di-effect-tooling                                                 |

### Tooling (Internal)

| Package           | Dependencies         | Responsibility            | Core Value                | Status      |
| ----------------- | -------------------- | ------------------------- | ------------------------- | ----------- |
| di-effect-tooling | core, compat, stdlib | Repo tooling + automation | CLI runtime + MCP helpers | Implemented |

### Tier 1: Core

| Package        | Dependencies                                                                                               | Responsibility                                   | Status      |
| -------------- | ---------------------------------------------------------------------------------------------------------- | ------------------------------------------------ | ----------- |
| di-effect-core | compat (attrs via compat), pyrsistent, pluggy, lazy-object-proxy, typing-extensions, packaging, cachetools | Core runtime + Effect + computation algebra + DI | Implemented |

### Tier 2: Domain Extensions

| Package            | Dependencies                  | Responsibility    | Core Value                                                               | Status      |
| ------------------ | ----------------------------- | ----------------- | ------------------------------------------------------------------------ | ----------- |
| di-effect-data     | core, compat, stdlib, db      | Data pipeline DSL | Pipeline DSL + core computation adapters + Dask/Ray distributed bindings | Implemented |
| di-effect-test     | core                          | Testing utilities | Mock injection + fixtures                                                | Implemented |
| di-effect-cli      | core, compat, stdlib, tooling | CLI helpers       | Rich/typer/tqdm adapters                                                 | Implemented |
| di-effect-security | core, compat                  | Security helpers  | bcrypt/pyjwt/crypto adapters                                             | Implemented |

Runtime performance and resilience helpers now live in `di-effect-core.runtime.*`,
`di-effect-stdlib.parallel`, and `di-effect-adapters.redis`.

### Tier 3: Integrations

| Package            | Dependencies         | Responsibility        | Core Value                                                                           | Status      |
| ------------------ | -------------------- | --------------------- | ------------------------------------------------------------------------------------ | ----------- |
| di-effect-surface  | core, compat, stdlib | Invocation surface    | Request scope + ASGI/WSGI wrappers + gRPC/MCP transport helpers                      | Implemented |
| di-effect-adapters | core, compat, stdlib | DB integration        | Session scope + transaction + Postgres/MySQL/MSSQL/DolphinDB/Redis/DuckDB connectors | Implemented |
| di-effect-adapters | core, compat         | Cloud SDK integration | Env credentials + boto3 session/client/resource helpers                              | Implemented |

### Tier 4: Advanced Extensions

| Package                 | Dependencies         | Responsibility | Core Value                    | Status      |
| ----------------------- | -------------------- | -------------- | ----------------------------- | ----------- |
| di-effect-observability | core, stdlib, compat | Observability  | OTel + Prometheus + structlog | Implemented |

Event primitives now converge across `di-effect-contracts`, `di-effect-orchestration`, and
`di-effect-adapters` rather than staying as a standalone package.

### Tier 5: Enterprise Scenarios

| Package                 | Dependencies                  | Responsibility        | Core Value                                             | Status      |
| ----------------------- | ----------------------------- | --------------------- | ------------------------------------------------------ | ----------- |
| di-effect-orchestration | core, compat, contracts, data | Workflow coordination | Workflow engines + messaging + reactive + saga helpers | Implemented |
| di-effect-governance    | core, compat                  | Data governance       | Lineage/catalog/metrics + DataHub/OpenLineage adapters | Implemented |
| di-effect-ai            | core, compat                  | AI agent integration  | LangChain/LlamaIndex/MCP                               | Implemented |

#### Platform Verticals (Future Optional)

The data-platform guide introduces finer-grained verticals (io/sql/quality/catalog/lineage/otel).
For now, these map to existing packages (dataeng/governance/observability). Split them out only when
the adapter surface justifies separate packages.

### Enterprise Readiness and Infinite Potential

- Stable core contracts enable long-term extension across domains.
- Multi-tenant scope and observability hooks support compliance and audit.
- Tiered packages allow staged adoption in regulated environments.
- The extension topology supports growth into governance, AI, and orchestration.

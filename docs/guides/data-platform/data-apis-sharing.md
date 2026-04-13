# Data Platform - Data APIs and Sharing

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

## Contents

- [Scope and Principles](#scope-and-principles)
- [Minimal Contract](#minimal-contract)
- [Interface Contract Examples (Minimal)](#interface-contract-examples-minimal)
- [Query Governance and Limits (Minimal)](#query-governance-and-limits-minimal)
- [Integration Patterns](#integration-patterns)
- [Adapter Deliverables (Minimum)](#adapter-deliverables-minimum)
- [Operational Guardrails](#operational-guardrails)
- [Versioning and Deprecation (Minimal)](#versioning-and-deprecation-minimal)
- [What This Guide Does Not Redesign](#what-this-guide-does-not-redesign)

______________________________________________________________________

## Scope and Principles

> **Goal**: Expose data products safely without reinventing serving stacks.

Key takeaways:

- Data APIs are consumption services layered on top of curated datasets.
- Governance and audit must apply to serving paths.
- Sharing is a contract, not a storage rewrite.
- APIs and sharing reuse the same Spec -> Plan -> Run substrate.

______________________________________________________________________

## Minimal Contract

> **Goal**: Use existing metadata to govern data exposure.

| Metadata key                | Purpose                           | Example         |
| --------------------------- | --------------------------------- | --------------- |
| `catalog.name`              | data product identity             | `orders_api`    |
| `schema.name`               | API schema (output step metadata) | `orders_api_v1` |
| `governance.classification` | data classification               | `pii`           |
| `governance.region`         | data residency region             | `cn-hk`         |
| `ownership.team`            | operational owner                 | `data-platform` |
| `sla.max_duration_s`        | request SLA                       | `2`             |
| `obs.freshness_sla_s`       | freshness SLA                     | `300`           |

Notes:

- Data APIs should reuse dataset ids from the catalog.
- `schema.name` is sourced from the output step that matches `dataset.id`.
- Audit events are mandatory for regulated datasets.
- Policy keys follow the policy registry SSOT; see 02_01_METADATA_POLICY and Policy DSL - Metadata
  Keys.

______________________________________________________________________

## Interface Contract Examples (Minimal)

> **Goal**: Provide concrete access contracts without vendor lock-in.

Key takeaways:

- Requests must be bounded (timeouts and limits).
- JDBC access is read-only and view-scoped.
- Stream subscriptions are incremental and checkpointed.

### REST Query Payload (Example)

```json
{
  "query": "select * from md_clean_tick_v where sym in ['A','B'] and date>=2025.01.01",
  "timeout_ms": 3000,
  "limit": 100000
}
```

### JDBC Query Constraints (Minimum)

- Read-only role, restricted to curated views.
- Enforce statement timeout and max rows.
- Block DDL/administrative commands.

### Stream Subscription Contract (Minimum)

- Topics: `tick`, `bar`, `factor` (or domain-specific equivalents).
- Schema: `ts`, `sym`, `payload` (plus `offset`/`event_id` for replay).
- Incremental delivery only; full snapshots must be batch paths.

______________________________________________________________________

## Query Governance and Limits (Minimal)

> **Goal**: Keep APIs predictable and safe under mixed workloads.

| Limit       | Default     | Enforcement  | Evidence         |
| ----------- | ----------- | ------------ | ---------------- |
| Timeout     | 2-5s        | gateway      | request logs     |
| Max rows    | 100k        | gateway      | response headers |
| Rate limit  | per tenant  | API gateway  | rate limit logs  |
| Concurrency | per tenant  | query engine | pool usage       |
| Export size | per request | export gate  | audit event      |

Notes:

- Align timeouts with `sla.max_duration_s` and `obs.freshness_sla_s`.
- Treat limits as service config; log decisions in the audit sink.

______________________________________________________________________

## Integration Patterns

| Pattern          | Description                               | When to use           |
| ---------------- | ----------------------------------------- | --------------------- |
| SQL views        | expose curated views via query engines    | BI and analytics      |
| REST/GraphQL API | wrap datasets in application APIs         | product-facing use    |
| Data sharing     | publish datasets to object storage or hub | cross-team sharing    |
| Caching layer    | accelerate hot datasets                   | low-latency consumers |

Minimal example (API contract):

```yaml
pipeline:
  metadata:
    catalog.name: orders_api
    dataset.id: ds://serving/orders_api
    governance.classification: pii
    governance.region: cn-hk
    ownership.team: data-platform
    workload.class: interactive
    sla.max_duration_s: 2
    obs.freshness_sla_s: 300
  steps:
    - name: publish_api
      outputs: [ds://serving/orders_api]
      metadata:
        schema.name: orders_api_v1
        schema.version: 1.0.0
```

______________________________________________________________________

## Adapter Deliverables (Minimum)

> **Goal**: Make data APIs and sharing operational with minimal artifacts.

| Deliverable     | Description                     | Verification signal |
| --------------- | ------------------------------- | ------------------- |
| Access controls | authN/authZ integration         | access audit logs   |
| API contract    | schema + version + SLA metadata | contract published  |
| Audit events    | access + data export events     | audit sink receives |
| Caching policy  | cache TTL + invalidation policy | hit ratio healthy   |
| Lineage hooks   | dataset -> API lineage emission | lineage graph OK    |

______________________________________________________________________

## Stage 2 PoC Reference

> **Goal**: Provide a runnable anchor that emits Data API metadata.

Key takeaways:

- Stage 2 governance PoC emits Data API metadata via `data_api_contract_from_spec`.
- The contract is derived from pipeline metadata plus output step schema metadata.

Example:

- [`examples/advanced_production/governance.py`](../../../examples/advanced_production/governance.py)

______________________________________________________________________

## Operational Guardrails

- Enforce authN/authZ via governance policies.
- Track access events for audit and anomaly detection.
- Version APIs with explicit deprecation windows.

______________________________________________________________________

## Versioning and Deprecation (Minimal)

> **Goal**: Keep API contracts stable while allowing safe evolution.

Key takeaways:

- API versions track `schema.name`/`schema.version`, not dataset ids.
- Deprecation windows are explicit and auditable.
- Major changes require a rollback plan and release gate.

Minimum rules:

- Version routes or headers (for example, `/v1/...` or `X-API-Version`).
- Keep `schema.name` aligned with the exposed version (example: `orders_api_v1`).
- Keep old versions read-only during the deprecation window.
- Emit `release.*` events for promotions and rollbacks.

Notes:

- Versioning is a service contract; do not add new metadata keys outside the registry.
- Use `release.version` and the script registry hash for audit trails.

______________________________________________________________________

## What This Guide Does Not Redesign

- API gateway implementations or service meshes.
- Vendor-specific sharing mechanisms.

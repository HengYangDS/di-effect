# Data Platform - Integration Recommendations

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

## Contents

- [Selection Principles](#selection-principles)
- [Adapter Contract Quick Map](#adapter-contract-quick-map)
- [Recommended Stacks by Capability](#recommended-stacks-by-capability)
- [Selection Matrix (Quick)](#selection-matrix-quick)
- [Redis vs Dragonfly (Cache and Checkpoint
  Stores)](#redis-vs-dragonfly-cache-and-checkpoint-stores)
- [Landing Paths (Minimum Viable)](#landing-paths-minimum-viable)
- [Landing Checklist (Minimum)](#landing-checklist-minimum)
- [Evaluation Matrix (Minimum)](#evaluation-matrix-minimum)
- [Landing Templates (Minimal)](#landing-templates-minimal)

**Continued**:

- [Template Checklist (Minimal)](#template-checklist-minimal)
- [Anti-Patterns (Avoid)](#anti-patterns-avoid)
- [What This Guide Does Not Redesign](#what-this-guide-does-not-redesign)

______________________________________________________________________

## Selection Principles

> **Goal**: Choose tools that fit the platform contracts with minimal coupling.

Key takeaways:

- Prefer tools with open metadata APIs and stable export formats.
- Avoid overlapping tools for the same capability unless required.
- Start with one tool per layer and integrate via adapters.
- Keep recommendations aligned with the data platform reference substrate.

______________________________________________________________________

## Adapter Contract Quick Map

> **Goal**: Keep integrations consistent with minimal metadata contracts.

| Capability          | Minimal contract keys (examples)                           | Output surface                     |
| ------------------- | ---------------------------------------------------------- | ---------------------------------- |
| Lineage             | `lineage.emit`, `inputs/outputs`, `catalog.*`              | lineage events                     |
| Data map/catalog    | `catalog.*`, `schema.*`, `ownership.*`                     | catalog ingest + data map snapshot |
| Data quality        | `quality.*`, `obs.*`                                       | quality reports + signals          |
| BI/semantic layer   | `bi.*`, `catalog.*`, `schema.*`, `quality.profile`         | semantic model + dashboards        |
| Streaming           | `trigger.*`, `checkpoint.*`, `obs.freshness_sla_s`         | stream checkpoints + metrics       |
| Feature store / ML  | `catalog.*`, `schema.*`, `quality.profile`, `lineage.emit` | feature registry + lineage         |
| Data APIs / sharing | `catalog.*`, `governance.*`, `sla.max_duration_s`          | API contract + audit events        |

Notes:

- Contracts remain metadata-only; adapters implement the actual integrations.
- Start with catalog + lineage before adding BI or APIs.
- Policy keys follow the policy registry SSOT; see 02_01_METADATA_POLICY and Policy DSL - Metadata
  Keys.
- Signals (for example, `quality.pass`, `data.freshness.s`) are emitted metrics, not metadata keys.

______________________________________________________________________

## Recommended Stacks by Capability

| Capability       | Suggested options (examples)                     | Use when                         |
| ---------------- | ------------------------------------------------ | -------------------------------- |
| Lineage events   | OpenLineage + Marquez                            | need portable lineage emission   |
| Metadata/catalog | DataHub or OpenMetadata or Apache Atlas          | need data map + governance       |
| Data quality     | Great Expectations or Soda Core                  | need batch quality validation    |
| BI/analytics     | Tableau / Power BI / Looker; Superset / Metabase | enterprise vs open-source BI     |
| Semantic layer   | dbt Semantic Layer or Cube                       | shared metrics + consistent KPIs |

Notes:

- Options are examples, not endorsements.
- Choose based on your governance and deployment model.

______________________________________________________________________

## Reference Service Bundles (Local)

> **Goal**: Provide runnable, modern service stacks aligned with adapter contracts.

Key takeaways:

- Each service has a docker compose file under [`tools/`](../../../tools/)
  ([RUN-33](../reference/runbook-registry.md); Airflow uses
  [RUN-28](../reference/runbook-registry.md)).
- Most compose files share the external network `tools_default` for cross-service interop.
- These are local/demo defaults; pin versions and harden secrets for prod.

| Capability     | Service          | Compose                                                                                                                                                                          | URL                      | Default                                  |
| -------------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ | ---------------------------------------- |
| Orchestration  | Airflow 3        | [`tools/airflow/docker-compose.airflow.yml`](../../../tools/airflow/docker-compose.airflow.yml) ([RUN-28](../reference/runbook-registry.md))                                     | `http://localhost:8084`  | `admin/__SET_ME__`                       |
| Orchestration  | Dagster          | [`tools/dagster/docker-compose.dagster.yml`](../../../tools/dagster/docker-compose.dagster.yml) ([RUN-33](../reference/runbook-registry.md))                                     | `http://localhost:3000`  | no auth (local)                          |
| Orchestration  | Prefect          | [`tools/prefect/docker-compose.prefect.yml`](../../../tools/prefect/docker-compose.prefect.yml) ([RUN-33](../reference/runbook-registry.md))                                     | `http://localhost:4200`  | basic auth `admin/__SET_ME__`            |
| Orchestration  | DolphinScheduler | [`tools/dolphinscheduler/docker-compose.dolphinscheduler.yml`](../../../tools/dolphinscheduler/docker-compose.dolphinscheduler.yml) ([RUN-33](../reference/runbook-registry.md)) | `http://localhost:12345` | bootstrap to `admin/__SET_ME__`          |
| Transformation | dbt docs         | [`tools/dbt/docker-compose.dbt.yml`](../../../tools/dbt/docker-compose.dbt.yml) ([RUN-33](../reference/runbook-registry.md))                                                     | `http://localhost:8085`  | no auth (local)                          |
| Lineage        | Marquez API      | [`tools/lineage/docker-compose.marquez.yml`](../../../tools/lineage/docker-compose.marquez.yml) ([RUN-33](../reference/runbook-registry.md))                                     | `http://localhost:5000`  | no auth (local)                          |
| Lineage UI     | Marquez Web      | [`tools/lineage/docker-compose.marquez.yml`](../../../tools/lineage/docker-compose.marquez.yml) ([RUN-33](../reference/runbook-registry.md))                                     | `http://localhost:3001`  | no auth (local)                          |
| Catalog        | DataHub GMS      | [`tools/datahub/docker-compose.datahub.yml`](../../../tools/datahub/docker-compose.datahub.yml) ([RUN-33](../reference/runbook-registry.md))                                     | `http://localhost:8086`  | no auth (local)                          |
| Catalog UI     | DataHub UI       | [`tools/datahub/docker-compose.datahub.yml`](../../../tools/datahub/docker-compose.datahub.yml) ([RUN-33](../reference/runbook-registry.md))                                     | `http://localhost:9002`  | `admin/__SET_ME__`                       |
| Data map       | FastAPI data map | [`tools/data_map/docker-compose.data-map.yml`](../../../tools/data_map/docker-compose.data-map.yml) ([RUN-33](../reference/runbook-registry.md))                                 | `http://localhost:8000`  | no auth (local)                          |
| BI             | Metabase         | [`tools/bi/docker-compose.metabase.yml`](../../../tools/bi/docker-compose.metabase.yml) ([RUN-33](../reference/runbook-registry.md))                                             | `http://localhost:3002`  | first-run setup (use `admin/__SET_ME__`) |
| BI             | Superset         | [`tools/bi/docker-compose.superset.yml`](../../../tools/bi/docker-compose.superset.yml) ([RUN-33](../reference/runbook-registry.md))                                             | `http://localhost:8088`  | `admin/__SET_ME__`                       |
| Monitoring     | Prometheus       | [`tools/monitoring/docker-compose.monitoring.yml`](../../../tools/monitoring/docker-compose.monitoring.yml) ([RUN-33](../reference/runbook-registry.md))                         | `http://localhost:9090`  | no auth (local)                          |
| Monitoring     | Grafana          | [`tools/monitoring/docker-compose.monitoring.yml`](../../../tools/monitoring/docker-compose.monitoring.yml) ([RUN-33](../reference/runbook-registry.md))                         | `http://localhost:3003`  | `admin/__SET_ME__`                       |

Notes:

- Create the shared network once if needed ([RUN-27](../reference/runbook-registry.md)).
- Run the integration stack first if you want DB dependencies
  ([RUN-40](../reference/runbook-registry.md); add `--profile heavy` for
  MSSQL/DolphinDB).
- Tool state is persisted under `var/tools/<tool>` for local stacks (Integration:
  `var/tools/integration/*`, DataHub: `var/tools/datahub/*`, Prefect: `var/tools/prefect`, Marquez:
  `var/tools/lineage/marquez-db`, Monitoring: `var/tools/monitoring/*`).
- DolphinScheduler includes a `dolphinscheduler-bootstrap` service that runs
  [`tools/dolphinscheduler/scripts/bootstrap_admin.py`](../../../tools/dolphinscheduler/scripts/bootstrap_admin.py) to switch the admin password to
  `__SET_ME__`. Override with `DOLPHINSCHEDULER_*` env vars as needed.
- DataHub quickstart uses its own `di_effect_datahub_network` and internal Kafka/MySQL/Elasticsearch
  with port offsets.
- Marquez uses [`tools/lineage/marquez.yml`](../../../tools/lineage/marquez.yml) for DB
  credentials and can be customized as needed.
- DataHub/Marquez compose files use mirror images to avoid Docker Hub connectivity issues; replace
  image prefixes if your environment has direct access.
- Default images are mirrored (swr.cn-north-4.myhuaweicloud.com); override `DATAHUB_*_IMAGE` vars to
  use upstream registries.
- Superset uses `dockerproxy.com/apache/superset:latest` because the Huawei mirror does not carry
  Superset tags; swap the image if your registry has direct Docker Hub access.
- Dagster base image uses `dockerproxy.com/library/python:3.10-slim` to avoid Docker Hub timeouts in
  restricted networks.

______________________________________________________________________

## Selection Matrix (Quick)

> **Goal**: Provide a pragmatic selection path without deep design.

| Decision point                | Default choice                  | When to deviate                     |
| ----------------------------- | ------------------------------- | ----------------------------------- |
| Need open lineage standard?   | OpenLineage + Marquez           | strict governance -> Atlas          |
| Need enterprise catalog?      | DataHub or OpenMetadata         | complex policy model -> Atlas       |
| Need open-source BI?          | Superset or Metabase            | enterprise SLAs -> Tableau/Power BI |
| Need shared metric layer?     | dbt Semantic Layer or Cube      | if metrics are app-owned            |
| Need quality checks in CI/CD? | Great Expectations or Soda Core | if runtime-only checks suffice      |

______________________________________________________________________

## Redis vs Dragonfly (Cache and Checkpoint Stores)

> **Goal**: Make the cache/checkpoint store decision explicit for data platform workloads.

Both Redis and Dragonfly speak the Redis protocol and can be used with the same `di-effect-db` Redis
connector. Treat Dragonfly as a drop-in option only when your usage stays within core Redis commands
(strings, hashes, sets, streams).

| Dimension              | Redis                                            | Dragonfly                                      | Implication for di-effect                                     |
| ---------------------- | ------------------------------------------------ | ---------------------------------------------- | ------------------------------------------------------------- |
| Protocol compatibility | Canonical Redis                                  | Redis protocol compatible                      | Use standard commands to keep drop-in portability.            |
| Performance scaling    | Single-threaded core; scale via sharding/cluster | Multi-threaded; higher per-node throughput     | Dragonfly suits hot-path caches/checkpoints on fewer nodes.   |
| Ecosystem/modules      | Wide module ecosystem (Search/JSON/TimeSeries)   | Limited module coverage                        | Use Redis if you need modules or advanced features.           |
| Ops maturity           | Very mature tooling and managed services         | Younger but stable                             | Redis is safer for conservative ops + managed cloud services. |
| Memory efficiency      | Solid, but capacity scales via cluster           | High memory efficiency per node                | Dragonfly is attractive for large in-memory datasets.         |
| HA/replication         | Sentinel/cluster + widespread support            | Replication available, fewer managed offerings | Redis for multi-region or managed HA needs.                   |

Decision lens (Dao -> Fa -> Shu -> Yong):

- Dao (invariants): keep the protocol surface portable, failures isolated, and semantics
  deterministic.
- Fa (contracts): checkpoints must be idempotent; TTL/eviction cannot violate plan determinism or
  replay safety.
- Shu (tooling): stick to core commands (`get/set`, hash, stream, sorted set); avoid modules for
  drop-in parity.
- Yong (scenarios): optimize for ops maturity in shared platforms, throughput in single-node hot
  paths.

Scenario defaults (reference guidance):

| Scenario               | Default backend   | Use Dragonfly when                                    | Use Redis when                            |
| ---------------------- | ----------------- | ----------------------------------------------------- | ----------------------------------------- |
| Data platform (shared) | Redis             | single-node hot checkpoints or large in-memory caches | managed HA, multi-region, or module needs |
| ML platform            | Redis             | training-time feature cache on a single node          | online feature store or shared infra      |
| Strategy research      | Dragonfly (local) | local iteration with large ephemeral state            | shared multi-user research services       |
| BI/analytics           | Redis             | rare; only for local, isolated cache                  | governance + predictable ops are primary  |
| AI integration         | Redis             | high-QPS local tool cache                             | cross-team portability and ops maturity   |

Recommendation for the di-effect data platform:

- Default to Redis as the canonical store (metadata uses `redis` everywhere).
- Use Dragonfly for high-throughput, single-node heavy cache/checkpoint needs when you do not rely
  on Redis modules or vendor-specific commands.
- Keep the protocol surface minimal (get/set, hash, stream, sorted sets) to preserve portability
  across Redis and Dragonfly.

Decision checklist:

- Need Redis modules or managed cloud Redis -> choose Redis.
- Need maximum single-node throughput with simple key/value semantics -> choose Dragonfly.
- Want strict portability across teams/environments -> choose Redis as the default.

______________________________________________________________________

## Landing Paths (Minimum Viable)

| Path                    | Steps (minimal)                                                              |
| ----------------------- | ---------------------------------------------------------------------------- |
| Lineage + data map      | Emit OpenLineage -> ingest into DataHub/OpenMetadata -> render lineage graph |
| BI + semantic layer     | Curated datasets -> semantic model -> BI dashboards                          |
| Quality + observability | Quality checks -> metrics + audit events -> alerting + dashboards            |
| API exposure            | Catalog dataset -> apply governance -> publish via API gateway               |

______________________________________________________________________

## Landing Checklist (Minimum)

> **Goal**: Provide a short, practical landing list per capability.

| Capability        | Minimum deliverables                               | Verification signal        |
| ----------------- | -------------------------------------------------- | -------------------------- |
| Lineage           | dataset ids + lineage emit + adapter export        | lineage graph renders      |
| Catalog/data map  | catalog ingest + ownership + schema version        | dataset searchable         |
| BI/semantic layer | curated datasets + `bi.*` metadata + access policy | dashboard connects         |
| Data quality      | checks + thresholds + gating policy                | quality pass/fail signal   |
| API/sharing       | access control + audit events + SLA metadata       | audit log entries          |
| Source resilience | ordered candidates + staleness bound               | audit event + freshness ok |

Notes:

- Keep the first landing minimal; expand only after usage is proven.
- Use the same dataset ids across catalog, lineage, and BI.
- The canonical acceptance list is [Integration Acceptance Checklist
  (Minimum)](appendix.md#integration-acceptance-checklist-minimum).
- Use [Canary and Rollback Template
  (Minimal)](appendix.md#canary-and-rollback-template-minimal) for canary/rollback template.
- Use [Signal Dictionary (Minimal)](appendix.md#signal-dictionary-minimal) for minimal signal
  names.
- Use [Default Thresholds (Minimal)](appendix.md#default-thresholds-minimal) for default threshold
  hints.
- Use [Tier-to-Threshold Matrix
  (Minimal)](appendix.md#tier-to-threshold-matrix-minimal) for tier-to-threshold mapping.

**Continued**:

- Align tier-specific acceptance with [Tier-to-Threshold Matrix
  (Minimal)](appendix.md#tier-to-threshold-matrix-minimal) when landing Gold/Silver/Bronze
  datasets.

______________________________________________________________________

## Evaluation Matrix (Minimum)

> **Goal**: Confirm an external platform is safe to land in production.

| Dimension    | Evidence (minimum)                                  | Pass criteria (minimum)                          |
| ------------ | --------------------------------------------------- | ------------------------------------------------ |
| Data quality | schema checks, null/continuity rules, key integrity | contracts pass with no critical violations       |
| Performance  | ingest throughput, query p95/p99, stream lag        | meets tier SLOs or approved baselines            |
| Consistency  | batch/stream parity, replay diff                    | parity within tolerance; idempotent replay       |
| Reliability  | failover drills, backlog recovery                   | RTO/RPO met; backlog clears within SLA           |
| Operations   | monitoring/alerting, backup/restore, rollback plan  | dashboards green; restore validated; rollback ok |

Notes:

- Use [Canary and Rollback Template
  (Minimal)](appendix.md#canary-and-rollback-template-minimal) for canary and rollback templates.
- Store validation evidence alongside PoC runs (see
  [RUN-21](../reference/runbook-registry.md)).

______________________________________________________________________

## Landing Templates (Minimal)

> **Goal**: Provide copy-paste starter templates aligned with platform contracts.

Lineage + catalog:

```yaml
pipeline:
  metadata:
    catalog.name: orders_core
    catalog.owner: commerce-analytics
    catalog.tier: gold
    schema.name: orders_v1
    schema.version: 1.0.0
    lineage.emit: true
    ownership.team: data-platform
```

Notes:

- Tiered acceptance gates follow [Tier-to-Threshold Matrix
  (Minimal)](appendix.md#tier-to-threshold-matrix-minimal).

BI + semantic layer:

```yaml
pipeline:
  metadata:
    catalog.name: orders_mart
    catalog.tier: gold
    bi.model: orders_mart
    bi.metrics: [gmv, order_count]
    bi.workspace: commerce-analytics
    quality.profile: bi
```

Notes:

- BI marts in gold tier must satisfy lineage + quality gates (Integration Acceptance Checklist
  (Minimum)).

Streaming pipeline:

```yaml
pipeline:
  metadata:
    trigger.type: event
    trigger.source: kafka
    trigger.event: topic://orders
steps:
  - name: ingest_orders
    metadata:
      checkpoint.store.type: redis
      checkpoint.store.uri: redis://checkpoint:6379/0
      checkpoint.key: orders:offset
```

Feature store publish:

```yaml
pipeline:
  metadata:
    catalog.name: features_orders
    catalog.tier: gold
    schema.name: features_v1
    quality.profile: ml_standard
```

Notes:

- Gold tier feature sets must pass PIT snapshot tests.

API exposure:

```yaml
pipeline:
  metadata:
    catalog.name: orders_api
    catalog.tier: gold
    governance.classification: pii
    governance.region: cn-hk
    sla.max_duration_s: 2
    obs.freshness_sla_s: 300
```

Notes:

- Gold tier APIs require audit + SLA compliance.

______________________________________________________________________

## Template Checklist (Minimal)

> **Goal**: Provide a single checklist that applies to all templates.

| Item                                                              | Required for      | Evidence                             |
| ----------------------------------------------------------------- | ----------------- | ------------------------------------ |
| `catalog.name` + `tier`                                           | all templates     | catalog entry visible                |
| `schema.name/version`                                             | datasets/features | schema registry record               |
| `lineage.emit`                                                    | gold/silver       | lineage export snapshot              |
| `quality.profile`                                                 | gold/silver       | quality report pass                  |
| `obs.freshness_sla_s`                                             | gold/silver       | freshness SLO green                  |
| `audit.sink`                                                      | gold + APIs       | audit events received                |
| `source.candidates` + `source.failover.mode` + `source.degrade.*` | multi-source only | audit event + freshness within bound |

Notes:

- Use [Integration Acceptance Checklist
  (Minimum)](appendix.md#integration-acceptance-checklist-minimum) and [Tier-to-Threshold Matrix
  (Minimal)](appendix.md#tier-to-threshold-matrix-minimal) for tier gate guidance.
- Use [Template-to-Acceptance Mapping
  (Minimal)](appendix.md#template-to-acceptance-mapping-minimal) for template-to-acceptance
  mapping.
- Failover evidence is required only when `source.candidates` is present.
- Evidence should be stored as CI artifacts.

______________________________________________________________________

## Anti-Patterns (Avoid)

- Running batch backfills and streaming hot paths in the same resource pool.
- Querying unpartitioned, ultra-large tables in production paths.
- Omitting idempotency keys for replayable pipelines.
- Skipping HA for critical stream tables or checkpoint stores.

______________________________________________________________________

## What This Guide Does Not Redesign

- Vendor-specific deployment architectures.
- Proprietary UI/BI workflow conventions.

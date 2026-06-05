# Data Platform - Ecosystem Integration Mechanisms

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Data Platform - Overview](data-platform-overview.md)
- **Status**: Active
- **Last Updated**: 2026-05-06

## Purpose

This document classifies ecosystem integrations for the quant data platform by mechanism, not by
vendor list. It is a routing map. Version facts stay in package-local registries and pyproject
extras; runtime stacks stay under `tools/**` and `.config/tooling/**`.

---

## Integration Law

Every ecosystem bridge must have exactly one semantic owner:

- Canonical business semantics stay in `PipelineSpec`, data IR, metadata policy, and repo kernel
  contracts.
- External systems are projections, adapters, SDK probes, service stacks, plugins, or MCP/tool
  endpoints.
- Optional dependencies are declared once by the owning package registry, then projected into
  pyproject extras and generated requirement groups.
- Runtime service state stays under `var/tools/**`; tracked service definitions stay under
  `tools/**` or `.config/tooling/**`.
- Plugin and MCP entry points must declare their extension point rather than hiding behavior behind
  an import side effect.

---

## Mechanism Catalog

| Mechanism                            | Quant Platform Role                                                   | Semantic Owner                                           | SSOT Surface                                               | Projection / Runtime                                          | Gate                                            |
| ------------------------------------ | --------------------------------------------------------------------- | -------------------------------------------------------- | ---------------------------------------------------------- | ------------------------------------------------------------- | ----------------------------------------------- |
| Pipeline orchestration projection    | Daily bars, factor refresh, backfill, market-data ingest DAGs         | `di-effect-orchestration`                                | `runtime.providers.registry`                               | Airflow, Dagster, Prefect, DolphinScheduler adapters          | provider registry drift tests                   |
| Durable worker runtime               | Exactly-once-ish long-running kernel work, retries, schedules, leases | Temporal worker seam                                     | Temporal runtime/tooling surfaces                          | `tools/autonomy/docker-compose.temporal.yml`, worker commands | Temporal runtime tests                          |
| Stream and reactive ingress          | Kafka topics, RabbitMQ queues, Rx local reactive flows                | `di-effect-orchestration`                                | `runtime.integrations.registry`                            | stream helpers and optional probes                            | orchestration integration registry tests        |
| Catalog and metadata                 | Dataset identity, owner, tags, table FQN, schema publication          | `di-effect-governance`                                   | `runtime.integrations.registry`                            | DataHub and OpenMetadata catalog helpers                      | governance registry tests                       |
| Lineage                              | Run/input/output lineage with IR facets                               | `di-effect-governance`                                   | `runtime.integrations.registry`                            | OpenLineage events and Marquez service backend                | OpenLineage distribution and service-only tests |
| Transform and quality                | dbt compile manifests, repo quality evidence, GX/Soda probes          | `di-effect-data`                                         | `quality.integrations.registry`                            | data-quality compatibility probes                             | dataeng requirement drift tests                 |
| Database/cache/object-store adapters | DolphinDB, DuckDB, ADBC, SQLAlchemy, RDBMS, Redis, S3, OSS            | `di-effect-adapters`                                     | `integrations.registry`                                    | adapter sessions, pools, cache, object-store helpers          | adapter registry drift tests                    |
| Network data ingress/egress          | HTTP API pulls, FTP vendor drops, SFTP secure file exchange           | `di-effect-data`                                         | `runtime.integrations.registry`, IO specs, policy registry | API source, FTP/SFTP object-store connectors                  | network connector and data-runtime drift tests  |
| Tabular/lake/compute runtime         | pandas, Polars, PyArrow, fsspec, Delta Lake, Dask, Ray, memmap        | `di-effect-data`                                         | `runtime.integrations.registry`                            | tabular frames, lakehouse helpers, distributed clients        | data-runtime registry drift tests               |
| Connector and data policy semantics  | Source/sink kinds, metadata keys, checkpoint state, resource policy   | `di-effect-data`                                         | `io.connectors.semantics`, IO specs, policy registries     | connector registration and pipeline IO runtime                | connector and policy drift tests                |
| Observability                        | Hook metrics, traces, slow resolution, runtime health                 | `di-effect-observability`                                | `runtime.integrations.registry`                            | Prometheus client and OpenTelemetry plugin                    | observability registry tests                    |
| AI/provider surface                  | LLM tools, MCP publication, LangChain/LlamaIndex/OpenAI calls         | `di-effect-ai`                                           | `providers.registry`                                       | provider helpers and MCP tool server projection               | AI provider registry tests                      |
| MCP tool bridge                      | Agent-visible repo/data-platform tools and validation profile         | `di-effect-tooling`                                      | `.config/tooling/mcp/*.toml`, pkgdata runtime              | generated MCP payloads and smoke calls                        | MCP render/smoke tests                          |
| CLI plugin extension                 | Local capability expansion without modifying core CLI                 | `di-effect-core` manifest plus `di-effect-cli` discovery | `Manifest`, `PLUGIN_GROUP`, scaffold output                | entry point group `di_effect_cli.plugins`                     | plugin manifest/schema/scaffold tests           |
| Tool-stack services                  | DataHub, lineage UI, BI, DBT, DolphinDB, scheduler stacks             | `di-effect-tooling` and `tools/**`                       | `.config/tooling/repo/tool_stack_registry.toml`            | compose files and tool commands                               | tool-stack drift checks                         |

---

## Quant Data Platform Flow

The intended flow is:

1. Define domain and processing intent in data specs, metadata policy, and `PipelineSpec`.
1. Compile once into canonical IR or orchestration source.
1. Project into optional control planes: Airflow/Dagster/Prefect/DolphinScheduler for scheduling,
   Temporal for durable kernel work, Kafka/Rabbit/Rx for event ingress.
1. Emit governance side effects from the canonical run envelope: OpenLineage for run lineage,
   DataHub/OpenMetadata for catalog state, Marquez as a lineage service backend.
1. Resolve DB/cache/object-store adapters through `di-effect-adapters.integrations.registry`, not
   per-file driver declarations.
1. Ingest vendor and API data through network connector semantics: `api` is an HTTP source, FTP is
   stdlib-backed legacy file exchange, and SFTP is a registry-backed optional secure file exchange.
1. Keep connector source/sink enums, policy requirements, object-store registration, and IO specs
   aligned through `di_effect_data.io.connectors.semantics`.
1. Materialize tabular/lake/compute runtime helpers through
   `di_effect_data.runtime.integrations.registry`.
1. Validate data products through the repo-owned data-quality registry; dbt/GX/Soda remain optional
   compatibility probes until a concrete adapter contract promotes a backend.
1. Observe and operate through OpenTelemetry, Prometheus, MCP smoke, and repo tool-stack checks.

---

## Non-Goals

- Do not make any external orchestrator the kernel runtime owner.
- Do not put vendor versions in this document.
- Do not add forwarding wrappers to preserve old integration names.
- Do not add unowned plugin or MCP side effects without manifest and profile coverage.

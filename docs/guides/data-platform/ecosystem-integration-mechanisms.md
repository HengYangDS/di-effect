---
subject: di-effect:guides:data-platform:ecosystem-integration-mechanisms
role: reference
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Ecosystem Integration Mechanisms

This page maps each kind of external system the data-platform kit meets to the package that owns the
integration and to the registry module that declares it. It names mechanisms, not versions: the
registries hold the requirements.

---

## How an integration is declared

- Each package declares its optional integrations once, in a registry module. The package manifest
  takes its extras from that registry, and one unit test per registry compares the two
  (`tests/unit/**/test_integration_registry.py`, `test_provider_registry.py`).
- Pipeline meaning stays in `PipelineSpec`, the data IR and the metadata policy. An external system
  is reached through an adapter, an emitter or a projection of the compiled pipeline.
- Source and sink kinds, and the metadata keys each kind requires, are defined in
  `di_effect_data.io.connectors.semantics`.
- A CLI plugin registers under the entry-point group `di_effect_cli.plugins` and describes itself
  with a `Manifest` (`di_effect_core.hooks.plugins`).

---

## Mechanism Catalog

| Mechanism                  | Systems                                                                        | Owner package             | Registry module                                |
| -------------------------- | ------------------------------------------------------------------------------ | ------------------------- | ---------------------------------------------- |
| Orchestration projection   | Airflow, Dagster, Prefect, DolphinScheduler                                    | `di-effect-orchestration` | `di_effect_orchestration.runtime.providers`    |
| Reactive input             | Rx                                                                             | `di-effect-orchestration` | `di_effect_orchestration.runtime.integrations` |
| Catalog and metadata       | OpenMetadata (REST over `httpx`)                                               | `di-effect-governance`    | `di_effect_governance.runtime.integrations`    |
| Lineage                    | OpenLineage events; OpenMetadata as the receiving service                      | `di-effect-governance`    | `di_effect_governance.runtime.integrations`    |
| Quality engines            | dbt, Great Expectations                                                        | `di-effect-data`          | `di_effect_data.quality.integrations`          |
| Databases, caches, storage | DolphinDB, DuckDB, ADBC, SQLAlchemy, Postgres, MySQL, MSSQL, SQLite, Redis     | `di-effect-adapters`      | `di_effect_adapters.integrations`              |
| Object storage, messaging  | S3 (`boto3`), OSS, FTP, SFTP (`paramiko`), fsspec, Kafka, RabbitMQ             | `di-effect-adapters`      | `di_effect_adapters.integrations`              |
| HTTP input                 | HTTP (urllib or `httpx`)                                                       | `di-effect-adapters`      | `di_effect_adapters.integrations`              |
| Tabular, lake and compute  | pandas, Polars, PyArrow, Delta Lake, Dask, Ray, memmap                         | `di-effect-data`          | `di_effect_data.runtime.integrations`          |
| Observability              | OpenTelemetry API and SDK, Prometheus client, psutil, structlog                | `di-effect-observability` | `di_effect_observability.runtime.integrations` |
| CLI plugins                | commands added to `di-effect` without changing the CLI package                 | `di-effect-cli`           | entry-point group `di_effect_cli.plugins`      |
| Local service stacks       | Postgres, MySQL, Redis, RabbitMQ, Redpanda, DolphinDB; OpenMetadata; Collector | `tools/`                  | [`tools/README.md`](../../../tools/README.md)  |

The quality registry declares the dbt requirement only; no product code calls dbt. Great
Expectations is called by `run_great_expectations_checks` in `di_effect_data.quality.engines`. Both
are optional integrations: the built-in checks run without either engine.

FTP, SQLite and urllib come with Python and have no registry record.

[DR-0050](../../decisions/dr-0050-data-platform-companion-services.md) selects the companion
services the product stands behind: OpenMetadata as the data map, OpenLineage as the lineage
standard and OpenTelemetry as the telemetry surface. The DataHub emitter, the OpenMetadata ingestion
distribution and the Marquez stack have left; the service tests prove each of the three against a
real server.

Code locations that an orchestrator imports are examples, not product code:
`examples/data_platform/stacks/` holds one directory each for Airflow, Dagster, Prefect and
DolphinScheduler. See the [data-platform examples](../../../examples/data_platform/README.md).

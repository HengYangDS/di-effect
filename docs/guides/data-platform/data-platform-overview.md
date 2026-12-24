---
subject: di-effect:guides:data-platform:data-platform-overview
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Overview

The data-platform kit is a set of libraries for describing data pipelines in Python and handing them
to the systems that run them. It is built on the di-effect container. It is not a platform: it ships
no scheduler, no storage engine, no service and no user interface.

---

## Goals and Non-Goals

| Type      | Items                                                                                                                                                                                        |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Goals     | declare a pipeline once as data; validate its metadata against one registry; compile it deterministically; project it for several orchestrators; describe data for a catalog and for lineage |
| Non-goals | replace an orchestrator or a storage engine; put a vendor runtime into the core; change what `Result`, `Effect`, `Computation` and `Injector` mean; enforce access to data                   |

---

## How a Pipeline Moves

```mermaid
flowchart LR
  DSL["DSL helpers"] --> Spec["PipelineSpec"]
  Spec --> Plan["PipelinePlan"]
  Plan --> Local["Local run"]
  Spec --> IO["IO run"]
  Spec --> Source["Compiled orchestration source"]
  Source --> Proj["Orchestrator projections"]
  Spec --> Map["Data map snapshot"]
  Plan --> IR["Pipeline IR"]
```

1. A pipeline is declared with the DSL and built into a `PipelineSpec` ([DSL Core](dsl.md)).
1. Validation checks the structure and the metadata against the policy registry
   ([`registry.toml`][registry-policy]; the rules are in the [Appendix](appendix.md)).
1. Compilation gives a `PipelinePlan` with a fixed step order and writes the pipeline IR
   ([Spec, Plan, Runner](spec-plan-runner.md),
   [IR Execution Architecture](ir-execution-architecture.md)).
1. The plan runs locally through the injector, or the spec runs through an `IOManager` that reads
   sources and writes sinks ([Connectors and IO](connectors.md)).
1. For an orchestrator the spec is compiled into an orchestration source and projected by an adapter
   ([Orchestration Adapters](adapters.md)).
1. Catalog, lineage and data map payloads are built from the same spec
   ([Governance and Observability](governance-observability.md)).

---

## Packages

| Package                   | Holds for the data platform                                                          |
| ------------------------- | ------------------------------------------------------------------------------------ |
| `di-effect-core`          | `Result`, `Effect`, `Computation`, the injector, hooks, the policy engine            |
| `di-effect-data`          | the DSL, specs, plans, IR, the policy registry, IO, CDC, checkpoints, quality checks |
| `di-effect-adapters`      | database, cache, storage and messaging clients; SQL execution; the DolphinDB adapter |
| `di-effect-orchestration` | orchestration compilation, the four orchestrator adapters, stream helpers            |
| `di-effect-governance`    | catalog and lineage payloads, redaction, audit events                                |
| `di-effect-observability` | the Prometheus and OpenTelemetry hook plugins                                        |
| `di-effect-cli`           | the `di-effect` console script                                                       |

[Ecosystem Integration Mechanisms](ecosystem-integration-mechanisms.md) lists the external systems
each package integrates and the extras that install them.

---

## Capability Map

"Exists in part" means code in a package with tests for the part the row names. "Exists" means code in a package with tests. "Example only" means the repository shows it in an
example and the packages hold no runtime for it. "Target" means design that is not built.

| Capability                        | Status               | What it is today                                                                                                                                                     |
| --------------------------------- | -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Pipeline declaration, validation  | Exists               | DSL, `PipelineSpec`, policy registry                                                                                                                                 |
| Compilation, local run            | Exists               | `PipelinePlan`, `PipelineRunner`; a local run does not pass data between steps                                                                                       |
| Batch IO                          | Exists               | thirteen connector kinds through an `IOManager`                                                                                                                      |
| SQL execution                     | Exists               | executors for SQLAlchemy and ADBC; the `rdbms` and `duckdb` kinds                                                                                                    |
| DolphinDB                         | Exists, with defects | session factory proved against a server; script runner defects ([SQL and DolphinDB](connectors/sql-and-dolphindb.md))                                                |
| Orchestrator projections          | Exists               | Airflow, Dagster, Prefect, DolphinScheduler; unit tests only, no run in an orchestrator                                                                              |
| CDC and point-in-time history     | Exists               | event normalization, zipper merge, checkpoints as functions over rows ([PIT and CDC](pit-cdc/foundations.md))                                                        |
| Quality checks                    | Exists               | four built-in checks and a Great Expectations runner; a step calls them itself                                                                                       |
| Data map snapshot, catalog tables | Exists               | snapshot from specs; OpenMetadata tables over REST, proved against OpenMetadata 2.1.1                                                                                |
| Lineage events                    | Exists               | OpenLineage events with physical namespaces and facets, proved as edges in OpenMetadata                                                                              |
| Telemetry                         | Exists               | Prometheus and OpenTelemetry hook plugins; spans proved through an OpenTelemetry Collector                                                                           |
| Pipeline IR                       | Exists               | canonical JSON, hashes, audit envelope; a first DuckDB path from IR that no runner uses                                                                              |
| Kafka input                       | Exists               | the `kafka` source reads a bounded batch of messages; stream context helpers                                                                                         |
| Distributed compute               | Exists               | helpers that create a Dask client or start Ray; no pipeline runner uses them                                                                                         |
| Streaming runtime, hot path       | Exists in part       | an Orca stream graph declaration, its script text and HA stream table key deduplication; hot-path specs are examples ([Hot Path SLA](operations/hot-path-sla-5s.md)) |
| Feature store                     | Example only         | `examples/data_platform/feature_store/`                                                                                                                              |
| BI and data API                   | Exists as documents  | `bi_contract` and `data_api_contract` build contract documents from metadata; no service                                                                             |
| Source failover                   | Target               | no code                                                                                                                                                              |
| Access control                    | Not in scope         | the kit describes data and does not enforce access                                                                                                                   |
| Platform for quant workloads      | Target               | [Quant Blueprint](quant-platform-blueprint.md)                                                                                                                       |

---

## Design Rules

The rules below are decided in records; the record holds the reasons.

- Business failures are values of `Result`; platform failures are exceptions
  ([DR-0023](../../decisions/dr-0023-result-type-definition.md),
  [DR-0028](../../decisions/dr-0028-error-channel-policy.md)).
- Integrations live in their own packages
  ([DR-0020](../../decisions/dr-0020-enterprise-architecture.md)) and are optional dependencies
  behind extras ([DR-0025](../../decisions/dr-0025-optional-dependencies.md)).
- The pipeline DSL and its metadata schema:
  [DR-0034](../../decisions/dr-0034-pipeline-dsl-specification.md).
- The orchestration adapter contract:
  [DR-0035](../../decisions/dr-0035-orchestration-adapter-contract.md).
- The IR and the audit envelope:
  [DR-0037](../../decisions/dr-0037-ir-foundation-and-audit-envelope.md).
- The companion services the product stands behind:
  [DR-0050](../../decisions/dr-0050-data-platform-companion-services.md).

---

## Examples

The examples under [`examples/data_platform/`](../../../examples/data_platform/README.md) are run by
[`test_examples_smoke.py`][test-smoke] and [`test_data_platform_examples.py`][test-examples].

| Directory        | Shows                                                             |
| ---------------- | ----------------------------------------------------------------- |
| `ingestion/`     | connector kinds: relational, object storage, Redis, memory-mapped |
| `cdc_pit/`       | change events, checkpoints and point-in-time state                |
| `fusion/`        | several sources and several sinks in one pipeline                 |
| `quant/`         | daily factor workflow, also against MySQL and DolphinDB           |
| `governance/`    | quality, lineage, catalog payloads, redaction                     |
| `observability/` | monitoring and health snapshots                                   |
| `streaming/`     | micro-batch processing                                            |
| `feature_store/` | a feature pipeline                                                |
| `orchestration/` | service orchestration with dependency injection                   |
| `hot_path/`      | hot-path specs for projection                                     |

[registry-policy]: ../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
[test-examples]: ../../../tests/integration/data_platform/test_data_platform_examples.py
[test-smoke]: ../../../tests/integration/examples/test_examples_smoke.py

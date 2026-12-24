---
subject: di-effect:guides:data-platform:quant-platform-blueprint
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Quant Blueprint (Centralized, Non-Colo)

This page is a target design for a centralized quant data platform built with the kit. It does not
describe support the product has. Every section whose heading begins with "Target" states design
goals; the section "What Exists Today" lists the parts the repository holds, and the last section
shows the projections that can be built today.

Co-located, sub-second systems are outside this design. They feed the centralized layer.

---

## Target: Assumptions

The target platform is designed for these assumptions. None of them is a measured property of the
kit.

- Target data domains: tick, snapshot, minute, daily, fundamentals, analyst notes, supply chain,
  industry, news and virtual positions.
- Target scale: about 200 datasets, growing to about 1000.
- Target sources: MySQL synchronization, FTP, object storage, APIs, files and backhaul from
  co-located feeds.
- Target store: DolphinDB as the primary warehouse, system of record and compute hub for the service
  window with point-in-time history; DuckLake as the open lakehouse for exported older history, raw
  ODS and research-derived data; object and file storage for archive, replay and interchange.
- Target orchestration: Airflow 3 and Dagster.
- Target service level: tick, snapshot and minute data within 5 seconds end to end; batch data less
  strict; point-in-time correctness always.
- Target consumers: analysis, mining, strategy research, live trading, risk, reporting and a data
  service.

---

## What Exists Today

| Target element                    | In the repository today                                                                                                                                                                                                                                                                       | Not in the repository                                   |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| Pipelines as specifications       | `PipelineSpec`, compilation, the pipeline IR ([DSL Core](dsl.md))                                                                                                                                                                                                                             | nothing further needed for the target                   |
| Sources                           | connector kinds for files, relational databases, object storage, FTP, HTTP, Kafka and binlog files ([Connectors](connectors.md))                                                                                                                                                              | a managed ingestion or CDC service                      |
| DolphinDB as system of record     | a session factory proved by a service test; a script runner with known defects ([SQL and DolphinDB](connectors/sql-and-dolphindb.md))                                                                                                                                                         | storage layout, warehouse tables, high availability     |
| Point-in-time history             | CDC and zipper helpers that work on rows in memory ([PIT and CDC](pit-cdc/foundations.md))                                                                                                                                                                                                    | tables, compaction, gap repair                          |
| Orchestration on Airflow, Dagster | projections of a compiled pipeline, covered by unit tests ([Orchestration Adapters](adapters.md))                                                                                                                                                                                             | a run in an orchestrator; a stack to start              |
| Hot path                          | two example specs whose steps are placeholders ([Hot Path SLA](operations/hot-path-sla-5s.md)); an Orca stream graph declaration and its script text (`di_effect_data.io.streaming.orca`)                                                                                                     | a streaming runtime, patch tables, measurements         |
| Data map and lineage              | a snapshot builder and an OpenLineage emitter ([Governance and Observability](governance-observability.md))                                                                                                                                                                                   | a data map service                                      |
| Serving                           | the `memmap` connector kind; contract documents built from metadata (`data_api_contract`, `bi_contract`)                                                                                                                                                                                      | a query or API service                                  |
| Dense matrix publication          | helpers in `di_effect_data.memmap` that map a file, or a directory of files with a manifest of type, shape and file names                                                                                                                                                                     | a publication record, an epoch, an atomic refresh       |
| Archive and exit formats          | readers and writers for Parquet and Delta tables; the lake's curated export, raw ODS landing and research-derived writer, the frozen archive lake's read-only reconciliation, and warm-back connectors ([Archive Lake](archive-lake.md), [DuckLake Research Zone](ducklake-research-zone.md)) | object storage and replication; Iceberg, Zarr, Icechunk |
| Monitoring                        | two hook plugins for Prometheus and OpenTelemetry                                                                                                                                                                                                                                             | dashboards and alerts                                   |

[DR-0050](../../decisions/dr-0050-data-platform-companion-services.md) selects OpenMetadata as the
data map and OpenLineage as the lineage standard.

The product records the selected target roles as data: `quant_platform_target_architecture()` in
`di_effect_data.platform.target_architecture` names DolphinDB as the primary warehouse, DuckLake as
the open lakehouse with Iceberg as its fallback, Orca as the stream runtime and the CDC mechanism of
each source. The record executes nothing. The repository holds the lake-side curated export, raw ODS
landing, research writer, warm-back connectors, an Orca stream graph declaration with its script
text and the key deduplication of HA stream table rows; it holds no managed CDC service.

Access control per tenant, dataset or field is not part of the kit: the kit describes data and does
not enforce access. In the target platform it belongs to the store and to the serving surfaces.

---

## Target: Layers

| Layer | Target service level | Target scope         | Target examples                 |
| ----- | -------------------- | -------------------- | ------------------------------- |
| L0    | sub-second           | co-located feeds     | raw feed, order book            |
| L1    | at most 5 s          | centralized hot path | tick, quote, snapshot, minute   |
| L2    | 1 to 5 min           | intraday enrichment  | news, analyst, supply chain     |
| L3    | same or next day     | batch and audit      | fundamentals, corporate actions |

Target: L1 is fast and minimal; L2 and L3 apply the full quality checks and finalize the
point-in-time history. L0 is a separate system.

---

## Target: Data Flow and Storage

```mermaid
flowchart LR
  Sources["Sources"] --> Landing["Landing"] --> ODS["ODS with history"] --> Curated["Curated"]
  Curated --> Serving["Serving"] --> Exports["Exports"]
```

Target flow:

1. Ingest raw data from the sources.
1. Normalize schema and time fields and store the result in the landing tables.
1. Merge change events and snapshots into zipper tables.
1. Build curated views and derived datasets.
1. Export to consumers: API, memory-mapped files, BI, risk.

Target storage: DolphinDB holds the landing, history, curated and serving state of the service
window. DuckLake is the open lakehouse for exported older history, raw ODS and research-derived
data; object and file storage hold archives and replays. Exports are versioned and tied to
`release.version`.

Target: two authorities by interval. DolphinDB is the primary warehouse and compute hub for the
service window; DuckLake is the open lakehouse for exported older history, raw ODS landing,
cross-source comparison and revision, and research-derived data. Data flows one way from DolphinDB
to the lake; a warm-back loads a day back on demand and is never a dual write. Iceberg version 2
with Lakekeeper is the fallback lake format.

Target: a deployment that is partly in a cloud is reached through what stays portable: the dataset
contracts, carriers in open formats on object storage, and metadata, lineage and telemetry emitted
in open standards. The object store and the table format hold data. They do not decide what a
dataset means.

`quant_platform_target_architecture()` records the lakehouse target: DolphinDB as the primary
warehouse, DuckLake as the open lakehouse with Iceberg as its fallback, and the one-way export and
on-demand warm-back between them. It names no archive format for the archive lake.

---

## Target: Consumers and Service Levels

| Consumer          | Target surface                 | Target data class           | Target service level |
| ----------------- | ------------------------------ | --------------------------- | -------------------- |
| Analysis          | DolphinDB query, memory-mapped | minute, daily, fundamentals | same or next day     |
| Mining            | DolphinDB, feature exports     | minute, intraday            | 5 min to 1 h         |
| Strategy research | memory-mapped files, snapshots | daily, minute               | minutes to hours     |
| Live trading      | hot API and cache              | tick, snapshot, minute      | at most 5 s          |
| Risk              | API and curated tables         | minute, daily               | at most 5 s intraday |
| Reporting         | BI and exports                 | daily, fundamentals         | next day             |

Target defaults by tier, set with `catalog.tier`:

| Tier   | Target hot-path freshness | Target enrichment | Target finalization | Target availability |
| ------ | ------------------------- | ----------------- | ------------------- | ------------------- |
| Gold   | at most 5 s               | at most 5 min     | same day, 03:00     | 99.9%               |
| Silver | at most 15 s              | at most 30 min    | next day, 08:00     | 99.5%               |
| Bronze | at most 60 s              | at most 2 h       | second day, 12:00   | 99.0%               |

---

## Target: Retention

| Dataset type          | Target hot store | Target warm store | Target total retention |
| --------------------- | ---------------- | ----------------- | ---------------------- |
| tick, quote, snapshot | 7 to 30 days     | 90 to 180 days    | 3 to 5 years           |
| minute bars           | 180 to 365 days  | 2 to 3 years      | 5 years or more        |
| daily bars            | 3 years or more  | 5 years or more   | 7 years or more        |
| fundamentals          | 3 years or more  | 5 years or more   | 7 years or more        |
| analyst notes, news   | 90 to 180 days   | 1 to 2 years      | 3 years or more        |
| zipper history        | 3 years or more  | 5 years or more   | 7 years or more        |

Target: `lifecycle.retention_days` and `lifecycle.archive_uri` carry these values as metadata. The
kit validates the keys; it deletes and archives nothing.

---

## Target: Hot Path and Patches

- Target: the first version of a minute bar is published within 5 s of the end of the minute.
- Target: a late event is written to a patch table with a patch version that only grows; the hot
  data is not rewritten.
- Target: a consumer reads the base and the latest patch; the nightly run finalizes the history.

[Hot Path SLA (5s)](operations/hot-path-sla-5s.md) holds the target service levels and the target
degradation order.

---

## Target: Dense Matrix Publication

One case of the hot path is a dense matrix that one writer refreshes during the day and that many
readers on the same host map into memory, for example a factor matrix read by dozens of strategies.
None of this section is built.

Target: a carrier is chosen by the boundary across which the data is published, not by one general
preference.

| Publication boundary                              | Target carrier                                                                                                          | Rejected simplification                               |
| ------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| Dense array on one host, refreshed in place       | a raw memory-mapped file, an `.npy` file opened memory-mapped, or shared memory written from Rust, each with a manifest | Zarr as a drop-in replacement for the mapped file     |
| Dense tensor snapshot on one host, read-only      | safetensors                                                                                                             | an array that is still being written                  |
| Table handed over in columns on one host          | Arrow IPC, memory-mapped, or Feather                                                                                    | a row format of the kit's own                         |
| Durable array of any dimension                    | Zarr version 3                                                                                                          | Zarr attributes as the owner of what a dataset means  |
| Versioned arrays on object storage                | Icechunk over Zarr                                                                                                      | the object store as the owner of what a dataset means |
| Durable table archive and exit from the warehouse | Parquet; DuckLake as the open lakehouse, with Iceberg version 2 as its fallback                                         | a lakehouse-first design                              |

Zarr replaces hand-written stores of chunked tensors. It is not a superset of a memory-mapped file
for dense data that many local readers share through the page cache.

Target: such a matrix is published under a record, not as a bare memory-mapped file. The record
holds:

- what is published: a subject identifier and the hash of its contract; shape, data type, memory
  order and dimensions; the versions of the calendar, the symbol universe and the feature;
- how it is refreshed: the cadence, the window in which the data counts as fresh and what a reader
  does with stale data; the writer, an epoch number and the update mode;
- how a refresh becomes visible: an atomic replacement of the whole matrix, or a sequence lock or
  read-copy-update when only part of it changes;
- the carrier: its identifier and version, the layout of its paths and where its metadata lives;
- what readers may rely on: the number of readers aimed at, the typical access pattern and the
  compatibility promise;
- integrity: a hash of the content, of a region or of a chunk, where that is feasible;
- proof: the commands that check the publication, measure it and compare it with a second carrier; a
  check for torn reads and for partial refreshes; references to the evidence of each refresh and
  validation; and a deletion test, which shows that the readers can move to another carrier and
  nothing about the meaning of the data has to be rewritten;
- the way out: a fallback carrier, a second carrier kept ready and the format in which the data
  leaves.

Target: the first carrier under such a record may still be a memory-mapped file. Shared memory
written from Rust replaces it only after it has shown equal results, safe fencing of readers during
a refresh and a gain in speed that matters. Rust is foreseen for the kernels that a profile shows to
be hot, for the handlers of mapped and shared memory, for acceleration over Arrow and DataFusion,
and for checksums and fences; the meaning of a pipeline stays where it is. The repository holds no
Rust code.

---

## Target: Dataset Onboarding

Target minimum metadata of a new dataset. All of these keys exist in the policy registry today, so a
pipeline can carry them and have them validated:

- `catalog.name`, `catalog.owner`, `catalog.tier`
- `ownership.team`, `governance.classification`
- `schema.name`, `schema.version`
- `source.type`, `source.uri`
- `quality.profile`, `quality.checks`
- `obs.freshness_sla_s` for a streaming dataset
- `lifecycle.retention_days`, `lifecycle.archive_uri`
- `backfill.window` or `backfill.event_window`
- `lineage.emit`

---

## Target: Known Risks

| Risk for the target             | Effect                           | Target mitigation                               |
| ------------------------------- | -------------------------------- | ----------------------------------------------- |
| 5 s level on a centralized path | bursts delay backhaul or compute | strict budget, degradation order, patch tables  |
| Governance applied too early    | slower delivery                  | introduce the strict profile in steps           |
| Growth to 1000 datasets         | metadata and lineage volume      | automated catalog synchronization, named owners |

---

## Target: Further Profiles, Not Planned

An earlier target design, of June 2026, foresaw three more profiles over the same dataset contracts.
Stream production: the kit states ordering, watermarks, checkpoints and idempotence, and Orca
stream graphs run the jobs. A lifecycle for machine-learning and deep-learning models: contracts for
features, labels, training runs and models, with registries, feature stores and serving stacks as
projections of them. Backtesting and trading: contracts for a backtest, a signal, a portfolio and
its risk, with engines, brokers and order systems as handlers. None of the three is built, and no
Change plans one. What the kit holds for streams is in "What Exists Today"; no package holds code
for model training, a model registry, a backtest or a trading adapter.

---

## Projections Available Today

The hot-path example specs can be compiled and projected. The orchestrator-facing source is compiled
with `compile_orchestration_source(...)` before any adapter is used; the result shows the shape of
the payload and runs nothing in an orchestrator.

```python
from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.platforms.dagster import DagsterAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from examples.data_platform.hot_path.pipeline import build_hot_path_l1_skeleton_spec
from examples.data_platform.hot_path.pipeline import build_hot_path_reconcile_spec

hot = compile_orchestration_source(build_hot_path_l1_skeleton_spec(), None, strict=True)
assert hot.plan.trigger.kind == "event"
assert hot.plan.issues == ()
dagster_payload = DagsterAdapter().export(hot)

cold = compile_orchestration_source(build_hot_path_reconcile_spec(), None, strict=True)
assert cold.plan.trigger.kind == "schedule"
assert cold.plan.issues == ()
airflow_payload = AirflowAdapter().export(cold)
```

Both specs compile under `strict=True` with no issue: the edges of the first follow from its
datasets and its `dataset.id` names the dataset that it publishes, and each DolphinDB sink names the
JSON `sink.path` that the sink writes without a DolphinDB client.

With the Dagster or Airflow SDK installed, `export_format="definitions"` and `export_format="dag"`
return the orchestrator's own objects. See [Orchestration Adapters](adapters.md).

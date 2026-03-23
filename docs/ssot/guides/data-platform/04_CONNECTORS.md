# Connectors

Status: Active
Last Updated: 2026-03-23


## Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

- [Compute and DataFrame Integrations](02_COMPUTE_AND_DATAFRAME_INTEGRATIONS.md)

- [Distributed Result Boundaries](03_DISTRIBUTED_RESULT_BOUNDARIES.md)

- [Data Flow Mapping - Dask/Ray/Polars/Arrow](04_DATA_FLOW_MAPPING_DASK_RAY_POLARS_ARROW.md)

- [Data Carrier Patterns - Quick](05_DATA_CARRIER_PATTERNS_QUICK.md)

- [Distributed Retry and Idempotency](06_DISTRIBUTED_RETRY_AND_IDEMPOTENCY.md)

- [Distributed Execution Cheatsheet](07_DISTRIBUTED_EXECUTION_CHEATSHEET.md)

## Compute and DataFrame Integrations

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

> **Goal**: Make Dask, Ray, Polars, and Arrow first-class extensions without changing core.

Key takeaways:

- Dask/Ray are adapter-driven; Polars/Arrow are IO/Schema-driven.
- Results stay small; large data is materialized as datasets.
- Schema validation stays external and versioned.

## Integration Matrix

| System | Surface                      | Best Fit             | Notes                          |
| ------ | ---------------------------- | -------------------- | ------------------------------ |
| Dask   | step adapter + IO manager    | distributed batch    | use futures for large payloads |
| Ray    | step adapter + remote runner | distributed batch/ML | use object refs                |
| Polars | step functions + IO manager  | local/medium batch   | use lazy frames                |
| Arrow  | schema + IO manager          | interop              | use Arrow tables for lineage   |

### Decision Checklist - Quick

| If you need             | Choose | Why                              |
| ----------------------- | ------ | -------------------------------- |
| Large fan-out batch     | Dask   | task graph + dataset persistence |
| Actor-style state or ML | Ray    | object store + actors            |
| Single-node ETL         | Polars | fast lazy engine                 |
| Zero-copy interchange   | Arrow  | columnar interop                 |

### Execution Model and Data Locality

> **Goal**: Match execution model to data gravity and minimize movement.

| System | Execution model       | Locality strategy                        | Data carrier                 |
| ------ | --------------------- | ---------------------------------------- | ---------------------------- |
| Dask   | task graph scheduling | co-locate workers with storage           | futures + persisted datasets |
| Ray    | actor/remote tasks    | object store locality + placement groups | object refs                  |
| Polars | lazy/eager engine     | pushdown scans on partitioned files      | lazy frame                   |
| Arrow  | columnar in-memory    | zero-copy between processes              | Arrow Table                  |

Notes:

- Prefer compute-to-data for large partitions.
- Use `governance.region`, `partition.*`, and `source.uri`/`sink.uri` to keep data in-region.
- Materialize to storage before crossing process boundaries.
- Keep `Result` payloads small.

Locality config hints (minimal):

```yaml
pipeline:
  metadata:
    partition.key: ds
    partition.granularity: day
    resource.queue: etl-heavy
steps:
  - name: extract_orders
    metadata:
      source.type: s3
      source.uri: s3://raw/orders
      source.format: parquet
      sink.type: s3
      sink.uri: s3://curated/orders
      sink.format: parquet
```

### Adapter Patterns - Minimal

```python
from typing import Callable, Iterable, List


def dask_map(client, fns: Iterable[Callable[..., object]]) -> List[object]:
    return client.gather([client.submit(fn) for fn in fns])


def ray_map(fns: Iterable[Callable[..., object]]) -> List[object]:
    import ray

    return ray.get([ray.remote(fn).remote() for fn in fns])
```

Distributed step config (minimal):

```yaml
steps:
  - name: featurize
    inputs: [ds://raw/events]
    outputs: [ds://curated/features]
    metadata:
      resource.cpu: 4
      resource.memory_mb: 16384
      resource.queue: dask-heavy
      checkpoint.key: features:ds
```

### Polars and Arrow IO Hints

| Format      | Reader                      | Writer                        |
| ----------- | --------------------------- | ----------------------------- |
| CSV         | `polars.read_csv`           | `df.write_csv`                |
| Parquet     | `polars.read_parquet`       | `df.write_parquet`            |
| IPC/Feather | `polars.read_ipc`           | `df.write_ipc`                |
| Arrow       | `pyarrow.Table.from_pandas` | `pyarrow.parquet.write_table` |

### di-effect-dataframe IO Helpers

```python
from di_effect_dataframe.io import read_csv
from di_effect_dataframe.io import read_parquet
from di_effect_dataframe.io import write_csv
from di_effect_dataframe.io import write_parquet

df = read_csv("data.csv")  # pandas or polars (if installed)
write_csv(df, "snapshot.csv", index=False)

table = read_parquet("data.parquet")  # pyarrow fallback if installed
write_parquet(table, "snapshot.parquet")
```

Example (Polars to Arrow):

```python
from typing import Any
import polars as pl


def load_arrow(path: str) -> Any:
    lf = pl.scan_parquet(path)  # lazy scan with pushdown
    df = lf.collect()  # materialize on worker
    return df.to_arrow()  # Arrow Table for interchange
```

Notes:

- Dask/Ray adapters live in `di-effect-distributed`.
- Polars/Arrow live in `di-effect-dataframe`.
- Use `schema.*` to validate Arrow table schemas.

## Distributed Result Boundaries

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

> **Goal**: Preserve Result semantics under distributed execution.

Key takeaways:

- `Result` remains the boundary type; adapters unwrap at orchestration edges.
- Failures are safe-encoded; payloads stay small.
- Large data is referenced or materialized, not returned.

Rules:

- Distributed tasks return `Result` where possible; adapters unwrap only at orchestrator boundaries.
- Exceptions inside remote tasks map to `Failure` with safe-encoded error payloads.
- `Result.success` values stay small; large payloads use object stores or dataset sinks.

Notes:

- Dask futures and Ray object refs should carry references, not full payloads.
- Use `inputs/outputs` to materialize large data.

## Data Flow Mapping - Dask/Ray/Polars/Arrow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

> **Goal**: Show how compute and IO map to DSL metadata.

Key takeaways:

- Metadata is the unifying contract across runtimes.
- Data carriers change by system, but `inputs/outputs` stay stable.
- IO managers abstract serialization and storage.

| Use Case      | Step Type     | Data Carrier | Metadata                       |
| ------------- | ------------- | ------------ | ------------------------------ |
| Dask batch    | step adapter  | futures      | `resource.*`, `inputs/outputs` |
| Ray batch/ML  | remote runner | object refs  | `resource.*`, `inputs/outputs` |
| Polars ETL    | step function | DataFrame    | `schema.*`, `obs.*`            |
| Arrow interop | IO manager    | Arrow Table  | `schema.*`, `catalog.*`        |

Notes:

- Keep step functions pure.
- IO managers handle serialization and storage.
- Adapters enforce resource and retry policies.

## Data Carrier Patterns - Quick

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

> **Goal**: Choose the safest data passing mode per runtime boundary.

| Mode        | Carrier             | Best for             | Boundary         |
| ----------- | ------------------- | -------------------- | ---------------- |
| In-memory   | Python objects      | local unit tests     | same process     |
| Remote refs | futures/object refs | distributed compute  | cross worker     |
| Dataset ids | `inputs/outputs`    | large data + lineage | storage boundary |

Decision rules (object ref vs dataset id):

| If data                | Choose     | Reason            | Example                 |
| ---------------------- | ---------- | ----------------- | ----------------------- |
| < 10 MB, stable schema | object ref | low overhead      | Ray object ref          |
| >= 10 MB or unknown    | dataset id | safe boundary     | `ds://curated/features` |
| Needs lineage/audit    | dataset id | explicit tracking | `inputs/outputs`        |
| Cross cluster/env      | dataset id | durable storage   | S3 path                 |

Observability impact:

| Carrier    | Lineage | Quality       | Audit        |
| ---------- | ------- | ------------- | ------------ |
| In-memory  | limited | local only    | minimal      |
| Remote ref | partial | task-level    | adapter logs |
| Dataset id | full    | dataset-level | audit sink   |

Hook trigger map:

| Carrier    | Trigger point | Hook/Signal                       | Notes                        |
| ---------- | ------------- | --------------------------------- | ---------------------------- |
| In-memory  | step end      | `quality.pass` (local)            | no external audit            |
| Remote ref | task end      | `task.failed`/`task.success`      | no dataset lineage           |
| Dataset id | after write   | `lineage.emitted`, `quality.pass` | requires `lineage.emit=true` |

Carrier guardrails:

| Anti-pattern               | Risk           | Rule                      | Fix                      |
| -------------------------- | -------------- | ------------------------- | ------------------------ |
| Large payload in `Result`  | memory blowup  | disallow in prod          | use dataset id           |
| Remote ref across env      | lost artifacts | block                     | persist to storage       |
| In-memory for prod lineage | missing audit  | block                     | declare `inputs/outputs` |
| Missing `audit.sink`       | trace gap      | warn in dev, fail in prod | set pipeline metadata    |

Closed-loop example (carrier + governance):

```yaml
pipeline:
  metadata:
    audit.sink: openlineage
    lineage.emit: true
    quality.profile: standard
    governance.classification: pii
steps:
  - name: extract_orders
    outputs: [ds://raw/orders]
  - name: build_features
    inputs: [ds://raw/orders]
    outputs: [ds://curated/features]
    metadata:
      quality.checks: [row_count, schema]
      quality.severity: fail
```

Notes:

- Use dataset ids for anything crossing process or cluster boundaries.
- Remote refs should point to persisted data when size is uncertain.
- In-memory mode should be limited to small fixtures.

Example (dataset ids for lineage):

```yaml
steps:
  - name: extract_orders
    outputs: [ds://raw/orders]
  - name: build_features
    inputs: [ds://raw/orders]
    outputs: [ds://curated/features]
```

Data carrier flow (lineage + quality):

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Compute["Compute"]
 direction LR
 A["Step Output"]
 B{Carrier}
 C["Local Test"]
 end
 subgraph Storage["Storage"]
 direction LR
 D["Ref Store"]
 E["Dataset Write"]
 end
 subgraph Governance["Governance"]
 direction LR
 F["Lineage Emit"]
 G["Quality Check"]
 end

 A --> B
 B -->|In-memory| C
 B -->|Remote ref| D
 B -->|Dataset id| E
 D --> E
 C --> F
 E --> F
 E --> G

classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
class A,C,D,E,F,G step
class B decision
```

## Distributed Retry and Idempotency

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

> **Goal**: Avoid duplicate side effects in distributed runs.

Key takeaways:

- Retries re-execute tasks; sinks must be idempotent.
- Idempotency keys combine run + step + partition.
- Storage boundaries enforce correctness, not the scheduler.

| Layer        | Strategy                   | Notes                   |
| ------------ | -------------------------- | ----------------------- |
| Step         | idempotency key            | `run_id:step:partition` |
| Storage      | upsert/merge               | deterministic writes    |
| Messaging    | commit after durable write | Kafka/RabbitMQ          |
| Orchestrator | retry policy               | backoff + max retries   |

Notes:

- For Dask/Ray, retries re-execute tasks.
- Sinks must be idempotent.
- Use `sink.mode=merge` where supported.

Retry budget (avoid double retry):

| Layer         | Scope        | Default | Rule                      |
| ------------- | ------------ | ------- | ------------------------- |
| Connector     | transient IO | 1-3     | small, fast               |
| Orchestrator  | step-level   | 0-1     | only if connector retries |
| Manual replay | window       | n/a     | use `backfill.*`          |

Notes:

- If connector retry profile is set, keep orchestrator retries low.
- Use `backfill.dedup_key` for safe replays.

Workload defaults (rule of thumb):

| Workload         | Connector retries | Orchestrator retries | Why                    |
| ---------------- | ----------------- | -------------------- | ---------------------- |
| Small API fetch  | 3                 | 0                    | avoid double retry     |
| Large batch ETL  | 1                 | 1                    | keep wall time bounded |
| ML feature build | 2                 | 0                    | idempotent at sink     |
| Critical finance | 1                 | 0                    | use manual replay      |

Retry budget balance (cost/latency):

| Priority | Budget      | SLA impact | Cost impact |
| -------- | ----------- | ---------- | ----------- |
| Low      | 0-1 retries | low        | low         |
| Medium   | 1-2 retries | medium     | medium      |
| High     | 2-3 retries | high       | high        |

Notes:

- Use low budget for strict SLAs.
- Use higher budget only with idempotent sinks.

Budget to max retries (rule of thumb):

| Budget | Connector retries | Orchestrator retries | Total | Use case     |
| ------ | ----------------- | -------------------- | ----- | ------------ |
| Low    | 1                 | 0                    | 1     | tight SLA    |
| Medium | 2                 | 0-1                  | 2-3   | balanced     |
| High   | 3                 | 0-1                  | 3-4   | non-critical |

SLA and cost guardrails:

| SLA tier | Cost cap | Budget | Action          |
| -------- | -------- | ------ | --------------- |
| Tight    | strict   | low    | disable retries |
| Standard | normal   | medium | limit retries   |
| Flexible | high     | high   | allow retries   |

Example (budget pinned):

```python
from di_effect_data.metadata_keys import SQL_PARAMS

pipeline_override = {
    "pipeline": {"metadata": {"sla.max_duration_s": 900}},
    "steps": [
        {
            "name": "extract_orders",
            "retries": 0,
            "metadata": {SQL_PARAMS: {"retry_profile": "fast"}},
        }
    ],
}
```

Retry budget decision (SLA vs cost):

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Risk["Risk + Cost"]
 direction LR
 A{SLA Tight?}
 D{Cost Sensitive?}
 end
 subgraph Idem["Idempotency"]
 direction LR
 H{Idempotent?}
 end
 subgraph Budget["Budget"]
 direction LR
 L["Retry Budget Low"]
 M["Retry Budget Med"]
 N["Budget High"]
 end

 A -->|Yes| L
 A -->|No| D
 D -->|Yes| L
 D -->|No| M
 M --> H
 H -->|Yes| N
 H -->|No| L

classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
class L,M,N step
class A,D,H decision
```

Retry and checkpoint recovery flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Execution["Execution"]
 direction LR
 A["Step Failure"]
 B{Idempotent?}
 C["Retry in budget"]
 E["Fail Fast"]
 G["Write Sink"]
 end
 subgraph Checkpoint["Checkpoint"]
 direction LR
 D{Checkpoint OK?}
 F["Replay Window"]
 H["Checkpoint Advance"]
 end
 subgraph Quality["Quality"]
 direction LR
 I["Quality Check"]
 J{Pass}
 K["Accept Run"]
 L["Quarantine Window"]
 end

 A --> B
 B -->|Yes| C --> G
 B -->|No| D
 D -->|No| E
 D -->|Yes| F --> G
 G --> H --> I --> J
 J -->|Yes| K
 J -->|No| L

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,C,E,F,G,H,I,K,L step
 class B,D,J decision
```

## Distributed Execution Cheatsheet

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

> **Goal**: Quick lookup for runtime defaults and boundaries.

Reader guide: Use this to align carrier, retries, and resource keys.

| Runtime | Carrier                   | Retry default | Resource keys | Notes                  |
| ------- | ------------------------- | ------------- | ------------- | ---------------------- |
| Dask    | futures + dataset ids     | low           | `resource.*`  | prefer compute-to-data |
| Ray     | object refs + dataset ids | low           | `resource.*`  | use actors for state   |
| Polars  | DataFrame + dataset ids   | none          | `resource.*`  | local or single node   |
| Arrow   | Arrow Table               | none          | `schema.*`    | interop boundary       |

Notes:

- Use dataset ids for lineage and quality.
- Keep retries low when connectors already retry.

Boundary examples (minimal):

```python
from typing import Callable, Optional, Tuple

from di_effect_compat.attrs import frozen, field
from pyrsistent import pmap
from pyrsistent.typing import PMap


@frozen(slots=True)
class StepSpec:
    name: str
    fn: Callable[..., object]
    inputs: Tuple[str, ...] = ()
    outputs: Tuple[str, ...] = ()
    retries: int = 0
    timeout_s: Optional[int] = None
    tags: Tuple[str, ...] = ()
    metadata: PMap[str, object] = field(factory=pmap, converter=pmap)


@frozen(slots=True)
class PipelineSpec:
    name: str
    steps: Tuple[StepSpec, ...]
    edges: Tuple[Tuple[str, str], ...]
    schedule: Optional[str] = None
    mode: str = "batch"
    metadata: PMap[str, object] = field(factory=pmap, converter=pmap)
```

## Data Platform - Connectors and IO - Distributed Compute

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Section Index

This document is split into focused sections:

- [Contents](01_DISTRIBUTED_COMPUTE/01_CONTENTS.md)
- [Compute and DataFrame
  Integrations](01_DISTRIBUTED_COMPUTE/02_COMPUTE_AND_DATAFRAME_INTEGRATIONS.md)
- [Distributed Result Boundaries](01_DISTRIBUTED_COMPUTE/03_DISTRIBUTED_RESULT_BOUNDARIES.md)
- [Data Flow Mapping -
  Dask/Ray/Polars/Arrow](01_DISTRIBUTED_COMPUTE/04_DATA_FLOW_MAPPING_DASK_RAY_POLARS_ARROW.md)
- [Data Carrier Patterns - Quick](01_DISTRIBUTED_COMPUTE/05_DATA_CARRIER_PATTERNS_QUICK.md)
- [Distributed Retry and
  Idempotency](01_DISTRIBUTED_COMPUTE/06_DISTRIBUTED_RETRY_AND_IDEMPOTENCY.md)
- [Distributed Execution Cheatsheet](01_DISTRIBUTED_COMPUTE/07_DISTRIBUTED_EXECUTION_CHEATSHEET.md)

For cross-links and navigation, use the section index above.

## Data Platform - Connectors and IO - Schema and Checkpoint

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Polars/Arrow Schema Alignment](#polarsarrow-schema-alignment)
- [Distributed Resource Isolation - Dask/Ray](#distributed-resource-isolation---daskray)
- [Distributed Checkpoint and Replay](#distributed-checkpoint-and-replay)
- [Multi-source Failover and Degradation (Minimal)](#multi-source-failover-and-degradation-minimal)
- [Candidate Source Consistency Checks (Minimal)](#candidate-source-consistency-checks-minimal)
- [Fusion Diff Template (Minimal)](#fusion-diff-template-minimal)


## Polars/Arrow Schema Alignment

> **Goal**: Keep schema contracts consistent across DataFrame and Arrow.

Key takeaways:

- `schema.*` declares contracts; Arrow validates on write.
- Compatibility checks live in CI and metadata.
- IO managers enforce schema at boundaries.

| Contract               | Enforcement       | Notes              |
| ---------------------- | ----------------- | ------------------ |
| `schema.*`             | validate on write | use Arrow schema   |
| `schema.compatibility` | CI gate           | backward/forward   |
| `schema.registry`      | adapter           | publish on release |

Notes:

- Polars can export Arrow tables.
- IO managers validate schema before writing.


## Schema Checkpoint Helper (Minimal)

> **Goal**: Persist a lightweight, deterministic schema snapshot for replay and gating.

Key takeaways:

- Use `di_effect_dataeng.schema_checkpoint.build_schema_checkpoint` to snapshot columns + hash.
- Use `validate_schema_checkpoint` for compatibility gates at read/write time.

Minimal usage (Python):

```python
from di_effect_dataeng.schema_checkpoint import build_schema_checkpoint
from di_effect_dataeng.schema_checkpoint import validate_schema_checkpoint

checkpoint = build_schema_checkpoint(frame, name="orders", version="v1")
validate_schema_checkpoint(frame, checkpoint)
```

Notes:

- Store the checkpoint in your schema registry or audit sink.
- Use `schema.*` metadata as the policy surface; checkpoints are operational evidence.


## Distributed Resource Isolation - Dask/Ray

> **Goal**: Prevent shared-cluster contention and ensure predictable capacity.

Key takeaways:

- Resource metadata maps directly to Dask/Ray limits.
- Isolation is a policy decision, not a runtime default.
- Placement groups/queues prevent noisy-neighbor issues.

| Resource    | Control                        | Mapping                                          |
| ----------- | ------------------------------ | ------------------------------------------------ |
| CPU/GPU     | `resource.cpu`, `resource.gpu` | Dask worker resources, Ray `num_cpus`/`num_gpus` |
| Memory      | `resource.memory_mb`           | Dask worker limits, Ray `memory`                 |
| Concurrency | `resource.concurrency`         | Dask queues, Ray placement groups                |
| Queue       | `resource.queue`               | Dask cluster name, Ray namespace                 |

Notes:

- Use placement groups for gang scheduling.
- Keep pool config in providers.
- Avoid per-step cluster spin-up unless required.


## Distributed Checkpoint and Replay

> **Goal**: Resume safely across distributed steps.

Key takeaways:

- Checkpoints are written after durable writes.
- Stores are external and pluggable.
- Replay uses `backfill.*` and idempotent sinks.

| Scope | Checkpoint               | Store                   |
| ----- | ------------------------ | ----------------------- |
| Dask  | partition offset         | Redis/PostgreSQL        |
| Ray   | object ref or dataset id | object store + registry |
| IO    | sink watermark           | target database         |

Notes:

- Use `checkpoint.*` metadata.
- Checkpoints are written after durable writes.
- Replay uses `backfill.*` and idempotent sinks.
- Redis store types include Redis-protocol engines (for example, Dragonfly); keep
  `checkpoint.store.type` as `redis` for portability.


## Multi-source Failover and Degradation (Minimal)

> **Goal**: Keep ingestion resilient without inflating the DSL.

Key takeaways:

- Multi-source fusion is explicit: ingest each source, then reconcile in a merge step.
- Failover is adapter-owned via ordered candidates.
- Degradation is bounded and auditable (last-success within a staleness window).

Minimal metadata:

| Key                              | Purpose                           | Example                                      |
| -------------------------------- | --------------------------------- | -------------------------------------------- |
| `source.candidates`              | ordered fallback sources          | `['s3://raw/orders', 'ftp://backup/orders']` |
| `source.failover.mode`           | failover behavior                 | `auto`                                       |
| `source.degrade.policy`          | all-candidates-fail behavior      | `last_success`                               |
| `source.degrade.max_staleness_s` | max staleness for degraded output | `86400`                                      |

Notes:

- When `source.candidates` is set, `source.uri` is treated as primary.
- `source.failover.mode=auto` switches to the next healthy candidate; `manual` blocks and alerts.
- `source.degrade.policy=last_success` uses the last successful snapshot or cached dataset if within
  `source.degrade.max_staleness_s`; `stop` fails fast.
- Degraded runs must be recorded in the audit sink with the chosen fallback source.

Failover flow (swimlane, minimal):

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 56.0, "padding": 12.0, "rankSpacing": 68.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Primary["Primary Source"]
 direction LR
 P1["Primary Read"]
 end
 subgraph Adapter["Adapter"]
 direction LR
 H["Health Check"]
 F{Failover}
 D["Degrade (Last OK)"]
 O["Output Dataset"]
 end
 subgraph Fallback["Fallback Source"]
 direction LR
 S1["Fallback Read"]
 end
 subgraph Audit["Audit"]
 direction LR
 A["Audit Event"]
 end

 P1 --> H
 H -->|ok| O --> A
 H -->|fail| F
 F -->|use fallback| S1 --> O
 F -->|none healthy| D --> O
```

Fusion pattern (minimal):

- Extract each source into its own dataset.
- Reconcile with a deterministic merge step (priority order, idempotent sink).
- Emit lineage to all inputs and the merged output.


## Candidate Source Consistency Checks (Minimal)

> **Goal**: Ensure primary and backup sources are safe to fuse.

Checklist (minimal):

| Check area           | Rule                                       | Evidence                 |
| -------------------- | ------------------------------------------ | ------------------------ |
| Schema compatibility | same `schema.name` + compatible version    | schema registry record   |
| Key uniqueness       | `backfill.dedup_key` stable across sources | dedup sample report      |
| Watermark alignment  | same `partition.key`/granularity           | partition stats          |
| Freshness parity     | lag difference within tolerance            | `data.freshness.s` delta |
| Volume bounds        | within `obs.volume.min/max`                | row count checks         |
| Transform parity     | identical business rules                   | checksum or diff report  |

Notes:

- If schema differs, use a normalization step before merge.
- Fail the merge if key or watermark alignment cannot be guaranteed.
- Use [Data Platform - Fusion Acceptance Use Cases (Minimal)](05_FUSION_ACCEPTANCE_CASES.md) for
  example evidence bundles.


## Fusion Diff Template (Minimal)

> **Goal**: Provide a short, repeatable validation template for multi-source merges.

Template (minimal):

| Check           | Method                     | Pass criteria               | Action if fail |
| --------------- | -------------------------- | --------------------------- | -------------- |
| Schema drift    | compare schemas/compat     | compatible versions         | block merge    |
| Row count delta | counts by partition        | within `obs.volume.min/max` | quarantine     |
| Checksum delta  | hash by partition          | match or within tolerance   | replay window  |
| Freshness delta | `data.freshness.s` compare | delta \<= tolerance         | degrade/alert  |

Notes:

- Store diff results in the audit sink and attach to the merge run.

## Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Connectors and IO - SQL and DolphinDB](../03_SQL_DOLPHINDB.md)

- [SQL-First Extraction and Loading](02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

- [DolphinDB In-Database Transform](03_DOLPHINDB_IN_DATABASE_TRANSFORM.md)

## Resource Resolution Behavior (Summary)

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

- Preferred: `res://` URIs resolved via the registry or pack layout.

- Accepted: `file://` and absolute paths for local development only (requires strict=false).

- Pack-relative paths are no longer supported; use `res://` URIs for reproducible runs.

## Separation of Concerns - SQL-First

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

| Concern          | Owner    | Artifact     | Notes                      |
| ---------------- | -------- | ------------ | -------------------------- |
| Query logic      | Analyst  | `.sql` files | Versioned with code        |
| Credentials      | Platform | DI providers | Secrets externalized       |
| Execution policy | Adapter  | SqlExecutor  | Retries, timeouts, metrics |
| Sink mapping     | Platform | IO manager   | File or DB sinks           |

## Adapter Execution and Parameter Binding

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

```python
from di_effect_compat.attrs import frozen
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_db.sql import SqlExecutor
from di_effect_db.sqlalchemy.executor import SqlAlchemyExecutor
from di_effect_db.sqlalchemy.engine import create_sqlalchemy_engine


@frozen(slots=True)
class DbConfig:
    dsn: str


@di.pure
def sql_executor(configuration: Inject[DbConfig]) -> SqlExecutor:
    engine = create_sqlalchemy_engine(configuration.dsn)
    return SqlAlchemyExecutor(engine)
```

Pooling (optional):

```python
from di_effect_db.sqlalchemy.engine import create_sqlalchemy_engine
from di_effect_db.sqlalchemy.engine import create_sqlalchemy_session_factory
from di_effect_db.sqlalchemy.config import SqlAlchemyEngineConfig
from di_effect_db.sqlalchemy.config import SqlAlchemySessionConfig
from di_effect_db.sqlalchemy.providers import sqlalchemy_session_factory
from di_effect_db.postgres import create_postgres_pool
from di_effect_db.sessions.scope import connection_scope

engine = create_sqlalchemy_engine("postgresql://admin:__SET_ME__@host/db")
session_factory = create_sqlalchemy_session_factory(
    engine, autoflush=False, expire_on_commit=False
)

pool = create_postgres_pool(
    "postgres://admin:__SET_ME__@host/db", min_size=1, max_size=10
)

with connection_scope(pool) as conn:
    # run SQL with conn
    pass

## DI provider wiring (optional)
session_factory = sqlalchemy_session_factory(
    SqlAlchemyEngineConfig(url="postgresql://admin:__SET_ME__@host/db"),
    SqlAlchemySessionConfig(session_kwargs={"autoflush": False}),
)
```

Notes:

- SQLAlchemy stays optional; use it when you need ORM or dialect features.
- For MySQL/MSSQL, use `create_mysql_pool` or `create_mssql_pool` for a simple pool, or rely on
  driver-level pooling.
- Pools are provider-owned; steps receive a client/session via DI.

## Provider Wiring - Framework

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

```python
DATASETS = {
    "orders_snapshot": {"uri": "s3://warehouse/orders_snapshot", "format": "parquet"},
    "orders_raw": {"uri": "/data/orders_raw.csv", "format": "csv"},
}
```

Notes:

- `SqlAlchemyExecutor` implements the `SqlExecutor` protocol for SQLAlchemy engines.
- Swap the executor for MySQL or MSSQL without changing app code.
- Credentials stay in config loaders or secret managers.
- Parameter binding stays outside core for flexibility.

## SQL Output Mapping - IO Managers

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

| Dataset           | Sink           | Format  | Example                          |
| ----------------- | -------------- | ------- | -------------------------------- |
| `orders_snapshot` | object storage | parquet | `s3://warehouse/orders_snapshot` |
| `orders_raw`      | local fs       | csv     | `/data/orders_raw.csv`           |

```python
from di_effect_data.io_spec.duckdb import duckdb_sink
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_PARAMS
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step

SRC = rdbms_source(table="orders")
SRC.update(
    {
        RESOURCE_URI: "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
        SQL_DIALECT: "postgres",
        SQL_PARAMS: {"ds": "2024-01-01"},
    }
)
SINK = duckdb_sink(
    table="orders",
    database="/data/warehouse.duckdb",
    mode="append",
)


@step
def transform(rows: object) -> object:
    return rows


etl = pipeline("orders_unified").steps(
    extract_step(name="extract_orders", source=SRC, outputs=("orders_stage",)),
    transform,
    load_step(name="load_orders", inputs=("orders_stage",), sink=SINK),
)
```

Notes:

- The dataset registry lives in config, not pipeline code.
- IO managers resolve dataset ids to locations and formats.

## Extract and Load Skeleton - Code-as-Config

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

```python
from typing import Mapping

from typing_extensions import Protocol


class SourceConnector(Protocol):
    def extract(self, meta: Mapping[str, object]) -> object:
        raise NotImplementedError("SourceConnector.extract must be implemented")


class SinkConnector(Protocol):
    def load(self, data: object, meta: Mapping[str, object]) -> object:
        raise NotImplementedError("SinkConnector.load must be implemented")
```

Notes:

- `extract_step` and `load_step` are DSL sugar around `source.*` and `sink.*`.
- Replace `source.type` with `file`, `ftp`, `s3`, or `api` as needed.
- Outputs remain datasets; IO managers handle file formats.
- For SQL-only, remove `transform`.
- For in-db ELT, replace `transform` + `load_step` with `dolphindb_step`.

## Connector Type Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

| Type        | Role   | Required Keys                      | Optional Keys                | Notes               |
| ----------- | ------ | ---------------------------------- | ---------------------------- | ------------------- |
| `rdbms`     | source | `RESOURCE_URI` or `source.table`   | `SQL_PARAMS`                 | Uses `SQL_DIALECT`  |
| `duckdb`    | source | `RESOURCE_URI` or `source.table`   | `source.params`              | DuckDB local DB     |
| `file`      | source | `source.path`                      | `source.format`              | csv/parquet/feather |
| `ftp`       | source | `source.uri`                       | `source.format`              | ftp(s)              |
| `s3`        | source | `source.uri`                       | `source.format`              | s3, s3a, or oss     |
| `api`       | source | `source.url`                       | `source.params`              | GET or POST         |
| `dolphindb` | source | `RESOURCE_URI`, `DDB_TARGET_TABLE` | `DDB_DATABASE`, `DDB_PARAMS` | script-driven       |
| `file`      | sink   | `sink.path`, `sink.format`         | -                            | csv/parquet/feather |
| `s3`        | sink   | `sink.uri`, `sink.format`          | -                            | object storage      |
| `duckdb`    | sink   | `sink.table`                       | `sink.database`, `sink.mode` | append/overwrite    |
| `dolphindb` | sink   | `sink.table`                       | `sink.database`, `sink.mode` | table load          |

Notes:

- Use `sink.mode` for append, overwrite, or merge behavior.
- For RDBMS, prefer `RESOURCE_URI` (res://) to keep SQL in files.
- For any source type, `source.candidates` and `source.degrade.*` enable failover and bounded
  degradation.
- When `RESOURCE_URI` points to a DolphinDB script, `DDB_TARGET_TABLE` is required (source or sink).

## DolphinDB Warehouse Metadata (SSOT)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

> **Goal**: Express DolphinDB table intent (TSDB/OLAP/stream/text/vector/plugin) as metadata.

Key metadata:

- `ddb.table.type`: `olap` / `tsdb` / `memory` / `stream` / `textdb` / `vectordb` / `plugin`
- `ddb.table.partition`: partition spec (engine-specific)
- `ddb.table.options`: engine options (compression, sort cols, cache, etc.)
- `ddb.plugin.name`: plugin name when `ddb.table.type=plugin`

Example (TSDB target):

```python
from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_TARGET_TABLE

sink = dolphindb_sink(
    database="dfs://warehouse",
    table="a_share_daily",
    table_type="tsdb",
    table_partition={"type": "hash", "columns": ["symbol"], "buckets": 32},
    table_options={"compression": "lz4", "sort_cols": ["symbol", "trade_date"]},
)
```

Notes:

- These keys are passed to the DolphinDB scripts; table creation remains script-driven.
- Use `ddb.table.type` to select TSDB/OLAP/stream/TextDB/VectorDB behavior inside the script.
- `ddb.table.partition` and `ddb.table.options` are intentionally generic to keep SSOT stable.
- Runtime merges `ddb.*` table intent keys into `ddb.params` when invoking scripts; explicit
  `ddb.params` keys take precedence.

## DolphinDB Ecosystem Constraints (SSOT)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

> **Goal**: Keep connectors and plugins aligned with server baselines.

Key constraints:

- Plugin version branches must match the DolphinDB server version; load only aligned plugins.
- Prefer the Grafana backend data source; the front-end plugin is not maintained.
- Evidence bundles for DolphinDB pipelines should include plugin inventory and connector versions.

Notes:

- Connector and plugin baselines are tracked in research and promoted when validated.
- Record plugin inventory and connector versions in PoC and E2E evidence packs.

## ETL Recipes - Minimal DSL

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

| Recipe                | Source                           | Sink                      | Required Keys                                                  |
| --------------------- | -------------------------------- | ------------------------- | -------------------------------------------------------------- |
| RDBMS -> File         | `source.type=rdbms`              | `sink.type=file`          | `RESOURCE_URI`, `SQL_DIALECT`, `sink.path`, `sink.format`      |
| RDBMS -> DuckDB       | `source.type=rdbms`              | `sink.type=duckdb`        | `RESOURCE_URI`, `SQL_DIALECT`, `sink.table`                    |
| File/FTP/S3 -> DuckDB | `source.type` in {file, ftp, s3} | `sink.type=duckdb`        | `source.path` or `source.uri`, `source.format`, `sink.table`   |
| API -> S3/File        | `source.type=api`                | `sink.type` in {s3, file} | `source.url`, `sink.uri` or `sink.path`, `sink.format`         |
| S3/File -> DolphinDB  | `source.type` in {s3, file}      | `sink.type=dolphindb`     | `source.uri` or `source.path`, `source.format`, `sink.table`   |
| DolphinDB -> File     | `source.type=dolphindb`          | `sink.type=file`          | `RESOURCE_URI`, `DDB_TARGET_TABLE`, `sink.path`, `sink.format` |

Notes:

- Formats include csv/parquet/feather.
- `source.params` applies to API queries.
- `sink.database` and `sink.mode` are optional for DuckDB/DolphinDB.
- IO managers can map JSON to parquet.

## API Reliability (HTTP Source)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

> **Goal**: Provide deterministic, bounded retries for API ingestion.

Supported retry keys:

- `source.retry.attempts` (int, default: 1)
- `source.retry.wait_s` (float, base wait seconds)
- `source.retry.backoff` (float, multiplier)
- `source.retry.max_wait_s` (float, cap for exponential backoff)
- `source.retry.jitter_s` (float, random jitter)
- `source.retry.on_status` (str, comma-separated HTTP status codes; default: `429,500,502,503,504`)

Example:

```python
extract_step(
    name="extract_api",
    source={
        "source.type": "api",
        "source.url": "https://api.example.com/orders",
        "source.params": {"timeout_s": 10},
    },
    metadata={
        "source.retry.attempts": 3,
        "source.retry.wait_s": 1.0,
        "source.retry.backoff": 2.0,
        "source.retry.max_wait_s": 8.0,
        "source.retry.on_status": "429,500,502,503,504",
    },
    outputs=("orders_raw",),
)
```

## Connector Contract - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

```python
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.pipeline.steps import dolphindb_step, pipeline, sql_step

sql_to_ddb = pipeline("orders_elt").steps(
    sql_step(
        name="extract_orders",
        resource_uri="res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
        dialect="postgres",
        outputs=("orders_stage",),
    ),
    dolphindb_step(
        name="load_orders",
        resource_uri="res://di-effect/examples/ddb/examples/orders/load_orders@v1",
        inputs=("orders_stage",),
        outputs=("dwd_orders_detail",),
        metadata={DDB_TARGET_TABLE: "orders_detail"},
    ),
)
```

Notes:

- Connectors resolve by `source.type` and `sink.type` providers.
- IO managers handle format conversion (csv/parquet/feather).
- Connectors live in extensions (for example `di-effect-db`, `di-effect-cloud`, `di-effect-api`).
- Use `sql_step` + `dolphindb_step` for RDBMS -> DolphinDB ELT.

## SQL-to-DolphinDB - ELT Pattern

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

```python
from typing import Mapping

from typing_extensions import Protocol


class DolphinDbClient(Protocol):
    def run_script(self, path: str, params: Mapping[str, object]) -> object:
        raise NotImplementedError("DolphinDbClient.run_script must be implemented")
```

Notes:

- `orders_stage` must be in a staging location readable by DolphinDB.
- Use `SQL_MODE="execute"` for DDL or merge operations when needed.

## Multi-source Fusion - Minimal DSL

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

> **Goal**: Combine primary/backup sources with deterministic merge and explicit degradation.

Key takeaways:

- Extract each source independently; keep lineage for every input.
- Primary step declares `source.candidates` and degrade policy.
- Merge uses a deterministic key + timestamp and idempotent sink.

Example (primary + backup + merge):

```python
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.io_spec.object_store import s3_source
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.pipeline.steps import extract_step, pipeline, sql_step

PRIMARY = rdbms_source(table="orders")
PRIMARY.update(
    {
        RESOURCE_URI: "res://di-effect/examples/sql/postgres/examples/orders/orders_primary@v1",
        SQL_DIALECT: "postgres",
        "source.candidates": ["s3://raw/orders_backup"],
        "source.failover.mode": "auto",
        "source.degrade.policy": "last_success",
        "source.degrade.max_staleness_s": 86400,
    }
)

BACKUP = s3_source(uri="s3://raw/orders_backup", fmt="parquet")

fusion = pipeline("orders_fusion").steps(
    extract_step(name="extract_primary", source=PRIMARY, outputs=("orders_a",)),
    extract_step(name="extract_backup", source=BACKUP, outputs=("orders_b",)),
    sql_step(
        name="merge_orders",
        resource_uri="res://di-effect/examples/sql/postgres/examples/orders/merge_orders@v1",
        dialect="postgres",
        inputs=("orders_a", "orders_b"),
        outputs=("orders_curated",),
        metadata={
            SQL_MODE: "execute",
            "sink.mode": "merge",
            "backfill.dedup_key": "order_id",
            "source.params": {
                "merge_key": "order_id",
                "merge_ts": "updated_at",
                "source_priority": ["orders_a", "orders_b"],
            },
        },
    ),
)
```

Notes:

- `merge_orders.sql` reads from datasets `orders_a` and `orders_b` via the dataset registry.
- Failover/degrade decisions are recorded in the audit sink.

Minimal merge SQL (portable pattern):

PostgreSQL:

```text
-- merge_orders.sql (postgres)
with unified as (
  select *, 'orders_a' as source_id from {{dataset('orders_a')}}
  union all
  select *, 'orders_b' as source_id from {{dataset('orders_b')}}
),
ranked as (
  select
    *,
    row_number() over (
      partition by order_id
      order by updated_at desc,
               case source_id when 'orders_a' then 1 else 2 end
    ) as rn
  from unified
)
select * from ranked where rn = 1;
```

DuckDB:

```text
-- merge_orders.sql (duckdb)
with unified as (
  select *, 'orders_a' as source_id from {{dataset('orders_a')}}
  union all
  select *, 'orders_b' as source_id from {{dataset('orders_b')}}
),
ranked as (
  select
    *,
    row_number() over (
      partition by order_id
      order by updated_at desc,
               case source_id when 'orders_a' then 1 else 2 end
    ) as rn
  from unified
)
select * from ranked where rn = 1;
```

MySQL 8+:

```text
-- merge_orders.sql (mysql 8+)
with unified as (
  select *, 'orders_a' as source_id from {{dataset('orders_a')}}
  union all
  select *, 'orders_b' as source_id from {{dataset('orders_b')}}
),
ranked as (
  select
    *,
    row_number() over (
      partition by order_id
      order by updated_at desc,
               case source_id when 'orders_a' then 1 else 2 end
    ) as rn
  from unified
)
select * from ranked where rn = 1;
```

SQL Server (MSSQL):

```text
-- merge_orders.sql (mssql)
with unified as (
  select *, 'orders_a' as source_id from {{dataset('orders_a')}}
  union all
  select *, 'orders_b' as source_id from {{dataset('orders_b')}}
),
ranked as (
  select
    *,
    row_number() over (
      partition by order_id
      order by updated_at desc,
               case source_id when 'orders_a' then 1 else 2 end
    ) as rn
  from unified
)
select * from ranked where rn = 1;
```

Notes:

- `{{dataset(...)}}` is adapter-templated to a physical table/view.
- Use `merge_key` and `merge_ts` names consistent with `source.params`.

## Multi-Source Merge and Conflict Policy

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

> **Goal**: Merge multiple sources deterministically with minimal app logic.

Reader guide: Use this for multi-source consolidation or late-arriving corrections.

| Policy          | Rule                  | Encoding                        | Notes                   |
| --------------- | --------------------- | ------------------------------- | ----------------------- |
| Source priority | prefer listed sources | `source.params.source_priority` | stable tie-breaker      |
| Latest update   | max timestamp         | `source.params.merge_ts`        | requires timestamp      |
| Dedup           | unique key            | `backfill.dedup_key`            | idempotent              |
| Quarantine      | isolate conflicts     | `quality.severity=fail`         | send to quarantine sink |

Minimal spec (merge by key + timestamp):

```yaml
steps:
  - name: merge_orders
    inputs: [ds://raw/orders_a, ds://raw/orders_b]
    outputs: [ds://curated/orders]
    metadata:
      sink.mode: merge
      backfill.dedup_key: order_id
      source.params:
        merge_key: order_id
        merge_ts: updated_at
        source_priority: [orders_a, orders_b]
```

Notes:

- Use dataset ids to keep lineage explicit.
- Conflicts should be logged and optionally quarantined.

Example (conflict resolution):

```text
orders_a: order_id=42, updated_at=2026-01-01T10:00:00Z, status=paid
orders_b: order_id=42, updated_at=2026-01-01T10:05:00Z, status=refunded
policy: merge_ts=updated_at, source_priority=[orders_a, orders_b]
result: status=refunded (latest timestamp wins)
```

Minimal merge SQL (windowed):

```sql
SELECT *
FROM (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY order_id
      ORDER BY updated_at DESC, source_priority ASC
    ) AS rn
  FROM orders_union
) t
WHERE rn = 1;
```

DSL example (multi-source merge):

```python
from di_effect_data.pipeline.steps import pipeline, merge_step

merge_orders = pipeline("orders_merge").steps(
    merge_step(
        name="merge_orders",
        inputs=("ds://raw/orders_a", "ds://raw/orders_b"),
        outputs=("ds://curated/orders",),
        metadata={
            "sink.mode": "merge",
            "backfill.dedup_key": "order_id",
            "source.params": {
                "merge_key": "order_id",
                "merge_ts": "updated_at",
                "source_priority": ["orders_a", "orders_b"],
            },
        },
    )
)
```

Conflict handling policy:

| Conflict type      | Action        | Signal            | Notes         |
| ------------------ | ------------- | ----------------- | ------------- |
| Same key, later ts | accept latest | `merge_ts`        | default       |
| Same key, equal ts | use priority  | `source_priority` | deterministic |
| Missing key        | drop          | `quality.failed`  | log           |
| Schema mismatch    | quarantine    | `quality.failed`  | block publish |

Merge observability (minimal):

| Metric        | Signal               | Target  | Alert        |
| ------------- | -------------------- | ------- | ------------ |
| Conflict rate | `merge.conflict_pct` | < 1%    | P2 if > 5%   |
| Coverage      | `merge.coverage_pct` | >= 0.99 | P1 if < 0.95 |
| Late updates  | `merge.late_count`   | 0       | P2 if > 0    |

## SQL-First Extraction and Loading

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - SQL and DolphinDB](../03_SQL_DOLPHINDB.md)

> **Goal**: Let analysts own `.sql` while pipelines stay declarative and minimal.

Key takeaways:

- SQL lives in files; pipelines reference paths and datasets.
- Executors and credentials are injected via providers.
- Outputs are resolved by IO managers, not step code.

```python
from di_effect_data.pipeline.steps import pipeline, sql_step

etl = pipeline("orders_etl").steps(
    sql_step(
        name="extract_orders",
        resource_uri="res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
        dialect="postgres",
        outputs=("orders_raw",),
    )
)
```

Preferred helper usage (script paths + metadata keys):

```python
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.pipeline.steps import extract_step

step = extract_step(
    name="extract_orders",
    source={"source.type": "rdbms", "source.table": "orders"},
    outputs=("orders_raw",),
    metadata={
        RESOURCE_URI: "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
        SQL_DIALECT: "postgres",
    },
)
```

Minimal DSL:

```python
from typing import Mapping

from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_keys import SQL_PARAMS
from di_effect_db.sql import SqlExecutor
from di_effect_db.sql import build_sql_params
from di_effect_db.sql import resolve_sql_mode
from di_effect_db.sql import run_sql_step
from di_effect_stdlib.resources import resolve_resource_path


def run_step(
    executor: SqlExecutor, meta: Mapping[str, object], runtime_ctx: Mapping[str, object]
) -> object:
    params = build_sql_params(meta, runtime_ctx)
    mode = resolve_sql_mode(meta)
    sql_path = resolve_resource_path(str(meta[RESOURCE_URI]), resource_type="sql")
    return run_sql_step(executor, path=str(sql_path), params=params, mode=mode)
```

Notes:

- Analysts edit `.sql`; app code points to paths and datasets.
- Connections and credentials are injected via providers.
- `outputs` map to file sinks (csv/parquet/feather) or DB tables via IO managers.
- Use `SQL_PARAMS` for runtime values.
- Use `SQL_MODE="execute"` for DDL or merge operations.

## Section Index

This document is split into focused sections:

- [Resource Resolution Behavior
  (Summary)](02_SQL_FIRST_EXTRACTION_AND_LOADING/01_RESOURCE_RESOLUTION_BEHAVIOR_SUMMARY.md)
- [Separation of Concerns -
  SQL-First](02_SQL_FIRST_EXTRACTION_AND_LOADING/02_SEPARATION_OF_CONCERNS_SQL_FIRST.md)
- [Adapter Execution and Parameter
  Binding](02_SQL_FIRST_EXTRACTION_AND_LOADING/03_ADAPTER_EXECUTION_AND_PARAMETER_BINDING.md)
- [Provider Wiring - Framework](02_SQL_FIRST_EXTRACTION_AND_LOADING/04_PROVIDER_WIRING_FRAMEWORK.md)
- [SQL Output Mapping - IO
  Managers](02_SQL_FIRST_EXTRACTION_AND_LOADING/05_SQL_OUTPUT_MAPPING_IO_MANAGERS.md)
- [Extract and Load Skeleton -
  Code-as-Config](02_SQL_FIRST_EXTRACTION_AND_LOADING/06_EXTRACT_AND_LOAD_SKELETON_CODE_AS_CONFIG.md)
- [Connector Type Matrix](02_SQL_FIRST_EXTRACTION_AND_LOADING/07_CONNECTOR_TYPE_MATRIX.md)
- [DolphinDB Warehouse Metadata
  (SSOT)](02_SQL_FIRST_EXTRACTION_AND_LOADING/08_DOLPHINDB_WAREHOUSE_METADATA_SSOT.md)
- [DolphinDB Ecosystem Constraints
  (SSOT)](02_SQL_FIRST_EXTRACTION_AND_LOADING/09_DOLPHINDB_ECOSYSTEM_CONSTRAINTS_SSOT.md)
- [ETL Recipes - Minimal DSL](02_SQL_FIRST_EXTRACTION_AND_LOADING/10_ETL_RECIPES_MINIMAL_DSL.md)
- [API Reliability (HTTP
  Source)](02_SQL_FIRST_EXTRACTION_AND_LOADING/11_API_RELIABILITY_HTTP_SOURCE.md)
- [Connector Contract -
  Minimal](02_SQL_FIRST_EXTRACTION_AND_LOADING/12_CONNECTOR_CONTRACT_MINIMAL.md)
- [SQL-to-DolphinDB - ELT
  Pattern](02_SQL_FIRST_EXTRACTION_AND_LOADING/13_SQL_TO_DOLPHINDB_ELT_PATTERN.md)
- [Multi-source Fusion - Minimal
  DSL](02_SQL_FIRST_EXTRACTION_AND_LOADING/14_MULTI_SOURCE_FUSION_MINIMAL_DSL.md)
- [Multi-Source Merge and Conflict
  Policy](02_SQL_FIRST_EXTRACTION_AND_LOADING/15_MULTI_SOURCE_MERGE_AND_CONFLICT_POLICY.md)

For cross-links and navigation, use the section index above.

## DolphinDB In-Database Transform

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - SQL and DolphinDB](../03_SQL_DOLPHINDB.md)

> **Goal**: Keep computation inside DolphinDB without dataframe extraction.

Key takeaways:

- Scripts execute in DolphinDB; steps return metadata or counts.
- Lineage still uses `inputs/outputs` even without data egress.
- Connection and pooling are owned by platform providers.

```python
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.pipeline.steps import dolphindb_step, pipeline

ddb = pipeline("orders_dwd").steps(
    dolphindb_step(
        name="derive_orders",
        resource_uri="res://di-effect/examples/ddb/examples/orders/derive_orders@v1",
        params={"src_db": "dfs://ods", "src_table": "orders"},
        metadata={
            DDB_DATABASE: "dfs://dwd",
            DDB_TARGET_TABLE: "orders_detail",
        },
        inputs=("ods_orders",),
        outputs=("dwd_orders_detail",),
    )
)
```

DolphinDB script (`res://di-effect/examples/ddb/examples/orders/derive_orders@v1`):

```text
src = loadTable("dfs://ods", "orders")
dst = select * from src where amount > 0
target = loadTable("dfs://dwd", "orders_detail")
tableInsert(target, dst)
```

Minimal DSL:

```python
from typing import Mapping
from di_effect_compat.attrs import frozen
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject


class DolphinDbClient:
    def run_script(self, resource_uri: str, params: Mapping[str, object]) -> object:
        return None


class DolphinDbSession(DolphinDbClient):
    def __init__(self, url: str, user: str, password: str) -> None:
        self.url = url
        self.user = user
        self.password = password


def run_ddb_step(
    client: DolphinDbClient,
    resource_uri: str,
    params: Mapping[str, object],
) -> object:
    return client.run_script(resource_uri, params)


@frozen(slots=True)
class DdbConfig:
    url: str
    user: str
    password: str


@di.pure
def dolphindb_client(configuration: Inject[DdbConfig]) -> DolphinDbClient:
    return DolphinDbSession(
        configuration.url, configuration.user, configuration.password
    )
```

Notes:

- Results stay inside DolphinDB; steps return metadata or row counts.
- `DDB_*` metadata declares database and target table policies.
- Scripts are versioned for rollback and audit.
- Prefer `tableInsert` for DFS tables to capture inserted row counts.
- Use `inputs/outputs` for lineage even when data stays in DB.
- `DDB_TARGET_TABLE` should match the table written.

Pooling (optional):

```python
from di_effect_db.dolphindb.pool import DolphinDbSessionPool
from di_effect_db.dolphindb.pool import DolphinDbPooledClient


@frozen(slots=True)
class DdbPoolConfig:
    url: str
    user: str
    password: str
    pool_size: int = 5
    keepalive_s: float = 0.0


@di.pure
def dolphindb_pool(configuration: Inject[DdbPoolConfig]) -> DolphinDbSessionPool:
    return DolphinDbSessionPool(
        configuration.url,
        configuration.user,
        configuration.password,
        max_size=configuration.pool_size,
        keepalive_s=configuration.keepalive_s,
    )


@di.pure
def dolphindb_pooled_client(pool: Inject[DolphinDbSessionPool]) -> DolphinDbClient:
    return DolphinDbPooledClient(pool)
```

## Separation of Concerns - DolphinDB

| Concern                | Owner               | Artifact        | Notes                      |
| ---------------------- | ------------------- | --------------- | -------------------------- |
| Transformation logic   | Analyst or engineer | `.dos` scripts  | Versioned with code        |
| Connection and session | Platform            | DI providers    | Pooling and auth           |
| Execution policy       | Adapter             | DolphinDbClient | Retries, timeouts, metrics |
| Lineage metadata       | Platform            | inputs/outputs  | Catalog and lineage        |

### Adapter and Provider Wiring - DolphinDB

```python
from di_effect_data.pipeline.steps import pipeline, dolphindb_step

layered = pipeline("orders_layers").steps(
    dolphindb_step(
        name="ods_to_dwd",
        resource_uri="res://di-effect/examples/ddb/examples/orders/ods_to_dwd@v1",
        inputs=("ods_orders",),
        outputs=("dwd_orders_detail",),
        metadata={DDB_TARGET_TABLE: "orders_detail"},
    ),
    dolphindb_step(
        name="dwd_to_dm",
        resource_uri="res://di-effect/examples/ddb/examples/orders/dwd_to_dm@v1",
        inputs=("dwd_orders_detail",),
        outputs=("dm_orders_summary",),
        metadata={DDB_TARGET_TABLE: "orders_summary"},
    ),
)
```

Notes:

- `DolphinDbSession` comes from `di-effect-db` (dolphindb adapter module).
- Load secrets via config or env, never inline in code.

### DolphinDB Layered Transform - ODS to DWD to DM

```python
pipeline_meta = {
    "release.version": "2.1.0",
}

script_registry = {
    "extract": {
        "path": "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
        "hash": "sha256:0123456789abcdef",
    },
    "transform": {
        "path": "res://di-effect/examples/sql/postgres/examples/orders/transform_orders@v1",
        "hash": "sha256:abcdef0123456789",
    },
    "load": {
        "path": "res://di-effect/examples/sql/postgres/examples/orders/load_orders@v1",
        "hash": "sha256:fedcba9876543210",
    },
}
```

Notes:

- Each step is a script artifact, so pipeline code stays minimal.
- Script hashes live in the script registry and are audited via `script.hash`.
- `inputs/outputs` document lineage across layers.

## Data Platform - Connectors and IO - SQL and DolphinDB

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Section Index

This document is split into focused sections:

- [Contents](03_SQL_DOLPHINDB/01_CONTENTS.md)
- [SQL-First Extraction and Loading](03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING.md)
- [DolphinDB In-Database Transform](03_SQL_DOLPHINDB/03_DOLPHINDB_IN_DATABASE_TRANSFORM.md)

For cross-links and navigation, use the section index above.

## Data Platform - Source Resilience Cheatsheet

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Minimal Keys](#minimal-keys)
- [Decision Rules (Minimal)](#decision-rules-minimal)
- [Do / Do Not](#do--do-not)
- [Pointers](#pointers)


## Purpose

> **Goal**: Give a one-page reference for multi-source failover and degradation.

Use when:

- Primary sources are unstable.
- You need bounded degradation with explicit audit.
- You must keep app-layer changes minimal.


## Minimal Keys

| Key                              | Meaning           | Example                      |
| -------------------------------- | ----------------- | ---------------------------- |
| `source.candidates`              | ordered fallbacks | `['s3://raw/orders_backup']` |
| `source.failover.mode`           | failover behavior | `auto`                       |
| `source.degrade.policy`          | degrade strategy  | `last_success`               |
| `source.degrade.max_staleness_s` | max stale output  | `86400`                      |

Notes:

- Key names are defined by the policy registry (`di_effect_data/pkgdata/policy/registry.toml`) (SSOT).
  Policy DSL - Metadata Keys in [Policy DSL - Metadata
  Keys](../90_APPENDIX/02_POLICY_DSL_METADATA_KEYS.md)
  mirrors the registry for documentation.


## Decision Rules (Minimal)

| Condition             | Action                   | Evidence                  |
| --------------------- | ------------------------ | ------------------------- |
| primary unhealthy     | switch to next candidate | audit event + source used |
| no healthy candidates | degrade or fail fast     | `source.degraded` signal  |
| staleness beyond max  | fail fast + page         | freshness breach          |


## Do / Do Not

Do:

- Keep fallback sources in the same schema family.
- Emit audit events for failover/degrade decisions.
- Use deterministic merge keys (`backfill.dedup_key`).

Do not:

- Hide degradation without audit.
- Merge sources with incompatible keys or partitions.
- Allow stale output beyond `source.degrade.max_staleness_s`.


## Pointers

- Full failover spec:
  [Data Platform - Connectors and IO - Schema and
  Checkpoint](02_SCHEMA_CHECKPOINT.md#multi-source-failover-and-degradation-minimal)
- Ops runbook:
  [Source Failover and Degradation
  (Minimal)](../07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/19_8_1_SOURCE_FAILOVER_AND_DEGRADATION_MINIMAL.md)
- Acceptance evidence:
  [Integration Acceptance Checklist
  (Minimum)](../90_APPENDIX/19_INTEGRATION_ACCEPTANCE_CHECKLIST_MINIMUM.md)
- Incident template:
  [Data Platform - Operations Runbook - Incident Template
  (Minimal)](../07_OPERATIONS/06_INCIDENT_TEMPLATE.md)

## Data Platform - Fusion Acceptance Use Cases (Minimal)

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Case 1: RDBMS Primary + S3 Backup](#case-1-rdbms-primary--s3-backup)
- [Case 2: Dual Vendor Feeds](#case-2-dual-vendor-feeds)
- [Quick Evidence Bundle (Minimal)](#quick-evidence-bundle-minimal)


## Purpose

> **Goal**: Provide minimal acceptance cases for multi-source fusion.

Use when:

- Primary + backup sources are fused.
- You need evidence for acceptance gates.


## Case 1: RDBMS Primary + S3 Backup

Scenario:

- Primary: RDBMS extract (`orders_a`)
- Backup: S3 snapshot (`orders_b`)
- Merge: deterministic key + timestamp

Acceptance checks:

| Check         | Evidence                                    | Pass criteria               |
| ------------- | ------------------------------------------- | --------------------------- |
| Row count     | counts by partition                         | within `obs.volume.min/max` |
| Checksum      | hash diff by partition                      | within tolerance            |
| Freshness     | `data.freshness.s` vs `obs.freshness_sla_s` | within SLA                  |
| Degrade trace | audit event + `source.degraded`             | recorded                    |

Sample diff SQL (portable):

```text
-- counts by partition
select
  ds,
  count(*) as cnt_a
from {{dataset('orders_a')}}
group by ds;

select
  ds,
  count(*) as cnt_b
from {{dataset('orders_b')}}
group by ds;
```

Checksum example (portable):

```text
-- checksum by partition (example hash)
select
  ds,
  md5(string_agg(cast(order_id as varchar), ',' order by order_id)) as checksum_a
from {{dataset('orders_a')}}
group by ds;
```

Notes:

- Use the same merge key and timestamp as in `source.params`.
- Store diff outputs in audit sink.


## Case 2: Dual Vendor Feeds

Scenario:

- Source A: vendor feed (`orders_vendor_a`)
- Source B: vendor feed (`orders_vendor_b`)
- Normalize to a common schema before merge.

Acceptance checks:

| Check             | Evidence                       | Pass criteria     |
| ----------------- | ------------------------------ | ----------------- |
| Schema alignment  | schema registry or schema diff | compatible        |
| Key uniqueness    | dedup sample report            | no duplicate keys |
| Merge determinism | repeat merge result checksum   | stable            |

Minimal normalization step:

```text
-- normalize_vendor.sql
select
  order_id,
  updated_at,
  amount,
  'vendor_a' as source_id
from {{dataset('orders_vendor_a')}}
```

Notes:

- Normalize before merge if source schemas differ.
- Enforce `backfill.dedup_key` on the merge step.


## Quick Evidence Bundle (Minimal)

- Partition counts (A vs B)
- Partition checksum (A vs B)
- `quality.pass` report
- `source.failover` or `source.degraded` audit event (if applicable)

## Data Platform - Multi-Sink Fan-Out PoC

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Fan-Out)](#poc-dsl-fan-out)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)


## Purpose

> **Goal**: Prove multi-sink fan-out is supported by the DSL and adapters.

This PoC shows a single transformed dataset being written to multiple sinks by modeling each output
as a dedicated `load_step`.


## Capability Statement

- Multi-sink output is modeled as **multiple `load_step` nodes** sharing the same upstream dataset.
- Each sink uses its own `sink.*` metadata (type, path, table, mode).
- Fan-out is inferred from shared `inputs/outputs`; explicit edges stay optional for non-IO control
  deps.
- Sink failover is **not** modeled as `sink.candidates` (not defined); use separate sinks or
  adapter-specific behavior if needed.
- Low-code execution uses `IOManager` + `run_pipeline_with_io`.


## PoC DSL (Fan-Out)

File: `examples/data_fusion/multi_sink.py`

```python
from di_effect_data.io_spec.files import file_sink, file_source
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step

source = file_source(path="/data/raw/orders.csv", fmt="csv")
sink_csv = file_sink(path="/data/curated/orders.csv", fmt="csv")
sink_json = file_sink(path="/data/curated/orders.json", fmt="json")


@step(inputs=("orders_raw",), outputs=("orders_curated",))
def transform_orders(rows):
    return [
        {
            "order_id": row["order_id"],
            "amount": row["amount"],
            "amount_taxed": round(row["amount"] * 1.1, 2),
        }
        for row in rows
    ]


builder = pipeline("orders_multi_sink").steps(
    extract_step(name="extract_orders", source=source, outputs=("orders_raw",)),
    transform_orders,
    load_step(name="load_csv", inputs=("orders_curated",), sink=sink_csv),
    load_step(name="load_json", inputs=("orders_curated",), sink=sink_json),
)
spec = builder.build()
```

Expected Mermaid diagram:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Extract["Extract orders"] --> Transform["Transform orders"]
  Transform --> Csv["Load CSV"]
  Transform --> Json["Load JSON"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Extract,Transform,Csv,Json step
```


## PoC ETL Run (Minimal)

The example runs a real ETL flow with only stdlib IO:

- Read CSV source (`source.*`)
- Transform rows (`transform_orders`)
- Write CSV + JSON sinks (`sink.*`)

Run:

```text
RUN-80 examples.data_fusion.multi_sink
```

Low-code runner:

```python
from di_effect_data.io_runtime import IOManager, run_pipeline_with_io
from di_effect_data.io_spec.files import file_sink, file_source
from di_effect_dataeng.io_connectors.registry import register_file_io

io_manager = IOManager()
register_file_io(io_manager)
source = file_source(path="/data/raw/orders.csv", fmt="csv")
sink_csv = file_sink(path="/data/curated/orders.csv", fmt="csv")
sink_json = file_sink(path="/data/curated/orders.json", fmt="json")
spec = (
    pipeline("orders_multi_sink")
    .steps(
        extract_step(name="extract_orders", source=source, outputs=("orders_raw",)),
        transform_orders,
        load_step(name="load_csv", inputs=("orders_curated",), sink=sink_csv),
        load_step(name="load_json", inputs=("orders_curated",), sink=sink_json),
    )
    .build()
)
run_pipeline_with_io(spec, io_manager)
```


## Execution Notes

- The DSL proof is structural: adapters resolve `sink.*` metadata per step.
- The PoC runner uses file sinks (csv/json) to keep the example dependency-free.
- In production, adapters resolve the same metadata to real sinks.


## Evidence Bundle

- Example file: `examples/data_fusion/multi_sink.py`
- Smoke test:
  `tests/integration/data_platform/test_data_platform_examples.py::test_multi_sink_example`
- DSL policy keys: `sink.*` in `docs/ssot/guides/data-platform/90_APPENDIX.md`

## Data Platform - DB and Object Store PoC

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Object Store to DB)](#poc-dsl-object-store-to-db)
- [PoC DSL (DB to Object Store)](#poc-dsl-db-to-object-store)
- [PoC DSL (Object Store Ingestion)](#poc-dsl-object-store-ingestion)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)


## Purpose

> **Goal**: Prove DB and object store connectors are modeled via `source.*` and `sink.*` metadata.

This PoC runs a full ETL that reads from an object store-like source (`s3`/`oss` metadata), loads to
a database (`rdbms` metadata), then reads back and exports to object store.


## Capability Statement

- `source.type = s3` + `source.uri` describe object store inputs (S3/OSS compatible).
- `sink.type = rdbms` + `sink.table` + `sink.database` describe DB outputs.
- The same spec is runnable locally via `IOManager` and portable to adapters.
- Linear ETL can omit explicit `connect`; the spec auto-chains steps in order.


## PoC DSL (Object Store to DB)

File: `examples/data_ingestion/hybrid_storage.py`

```python
from di_effect_data.io_spec.rdbms import rdbms_sink
from di_effect_data.io_spec.object_store import s3_source
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step

source = s3_source(uri="s3://demo-bucket/orders_raw.csv", fmt="csv")
sink = rdbms_sink(
    table="orders_curated",
    database="/tmp/warehouse.db",
    mode="overwrite",
)


@step(inputs=("orders_raw",), outputs=("orders_curated",))
def transform_orders(rows): ...


@step(inputs=("orders_raw",), outputs=("orders_rows",))
def parse_orders(raw_bytes): ...


spec = (
    pipeline("orders_object_store_to_db")
    .steps(
        extract_step(name="extract_orders", source=source, outputs=("orders_raw",)),
        parse_orders,
        transform_orders,
        load_step(name="load_db", inputs=("orders_curated",), sink=sink),
    )
    .build()
)
```


## PoC DSL (DB to Object Store)

```python
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.io_spec.object_store import s3_sink

source = rdbms_source(table="orders_curated", database="/tmp/warehouse.db")
sink = s3_sink(uri="s3://demo-bucket/orders_curated.json", fmt="json")


@step(name="prepare_export", inputs=("orders_curated",), outputs=("orders_export",))
def prepare_export(rows): ...


spec = (
    pipeline("orders_db_to_object_store")
    .steps(
        extract_step(name="extract_db", source=source, outputs=("orders_curated",)),
        prepare_export,
        load_step(name="load_object", inputs=("orders_export",), sink=sink),
    )
    .build()
)
```


## PoC DSL (Object Store Ingestion)

File: `examples/data_ingestion/object_store.py`

```python
from di_effect_data.io_spec.object_store import oss_sink, s3_source
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step
from di_effect_dataeng.io_connectors.registry import register_object_store_io

source = s3_source(uri="s3://demo-bucket/orders.csv", fmt="csv")
sink_oss = oss_sink(uri="oss://warehouse/orders.json", fmt="json")


@step(inputs=("orders_raw",), outputs=("orders_rows",))
def parse_orders(raw_bytes): ...


spec = (
    pipeline("orders_object_store_ingestion")
    .steps(
        extract_step(name="extract_orders", source=source, outputs=("orders_raw",)),
        parse_orders,
        load_step(name="load_oss", inputs=("orders_rows",), sink=sink_oss),
    )
    .build()
)

io_manager = IOManager()
register_object_store_io(io_manager)
run_pipeline_with_io(spec, io_manager)
```


## PoC ETL Run (Minimal)

Run:

```text
RUN-80 examples.data_ingestion.hybrid_storage
```

Low-code runner:

```python
from di_effect_data.io_runtime import IOManager, run_pipeline_with_io
from di_effect_dataeng.io_connectors.registry import register_object_store_io
from di_effect_dataeng.io_connectors.registry import register_rdbms_io

io_manager = IOManager()
register_object_store_io(io_manager)
register_rdbms_io(io_manager)
run_pipeline_with_io(spec, io_manager)
```


## Execution Notes

- The PoC uses a stubbed S3 client; `register_object_store_io` decodes CSV when `source.format=csv`.
- `parse_orders` still casts into numeric types for the transform step.
- `rdbms` is implemented with SQLite for a dependency-free demo; production adapters map to real
  DBs.
- For multi-sink, add multiple `load_step` nodes sharing the same upstream dataset; explicit edges
  are optional.


## Evidence Bundle

- Example file: `examples/data_ingestion/hybrid_storage.py`
- Smoke test:
  `tests/integration/data_platform/test_data_platform_examples.py::test_db_object_store_example`
- DSL policy keys: `source.*`, `sink.*` in `docs/ssot/guides/data-platform/90_APPENDIX.md`

## Data Platform - Redis Snapshot PoC

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Snapshot)](#poc-dsl-snapshot)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)


## Purpose

> **Goal**: Prove Redis batch snapshots are supported by the DSL + IO connectors.

This PoC shows a Redis key snapshot being extracted and written to a JSON file sink using
`source.type=redis` and `sink.type=file`.


## Capability Statement

- Redis snapshots use `source.type=redis` with `source.uri` and optional `source.params` (e.g.,
  `match`, `decode`, `count`).
- Snapshot results are a mapping keyed by Redis keys (type + value).
- The PoC uses the same low-code runner pattern as other IO examples.
- Sink writing is handled by `register_file_io` (`sink.format=json`).


## PoC DSL (Snapshot)

File: `examples/data_ingestion/redis_snapshot.py`

```python
from di_effect_data.io_spec.files import file_sink
from di_effect_data.io_spec.redis import redis_source
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline

source = redis_source("redis://host:6379/0", match="orders:*", decode=True)
sink = file_sink(path="/data/redis_snapshot.json", fmt="json")

spec = (
    pipeline("orders_redis_snapshot")
    .steps(
        extract_step(name="extract_redis", source=source, outputs=("snapshot",)),
        load_step(name="load_snapshot", inputs=("snapshot",), sink=sink),
    )
    .build()
)
```

Expected Mermaid diagram:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Extract["Extract Redis"] --> Load["Load snapshot"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Extract,Load step
```


## PoC ETL Run (Minimal)

Run:

```text
RUN-80 examples.data_ingestion.redis_snapshot
```

Low-code runner:

```python
from di_effect_data.io_runtime import IOManager, run_pipeline_with_io
from di_effect_dataeng.io_connectors.registry import (
    register_file_io,
    register_redis_snapshot_io,
)

io_manager = IOManager()
register_redis_snapshot_io(io_manager)
register_file_io(io_manager)
run_pipeline_with_io(spec, io_manager)
```


## Execution Notes

- The example uses a stubbed Redis client to keep the PoC dependency-free.
- `source.uri` is required by policy even when a client is injected.
- Redis-protocol engines (for example, Dragonfly) can be used as drop-in options; keep
  `source.type=redis` and `source.uri` in the `redis://` scheme for portability.
- Snapshot decoding is controlled by `source.params.decode`.


## Evidence Bundle

- Example file: `examples/data_ingestion/redis_snapshot.py`
- Smoke test:
  `tests/integration/data_platform/test_data_platform_examples.py::test_redis_snapshot_example`
- DSL policy keys: `source.*`/`sink.*` in `docs/ssot/guides/data-platform/90_APPENDIX.md`

## Data Platform - RDBMS to DolphinDB PoC

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (RDBMS to DolphinDB + CSV)](#poc-dsl-rdbms-to-dolphindb--csv)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)


## Purpose

> **Goal**: Show RDBMS extraction (MySQL-style) into DolphinDB with a CSV fan-out sink.

This PoC is batch-first and demonstrates a SQL-driven extract with `source.type = rdbms`, then
writes to DolphinDB (`sink.type = dolphindb`) and a CSV export sink.


## Capability Statement

- `source.type = rdbms` + `source.table` + `source.params` describe SQL sources.
- `resource.uri` + `SQL_DIALECT` define the script and dialect (`mysql` shown).
- `sink.type = dolphindb` + `sink.database` + `sink.table` describe DolphinDB outputs.
- Multi-sink fan-out is inferred via shared `inputs/outputs`; explicit edges stay optional.


## PoC DSL (RDBMS to DolphinDB + CSV)

File: `examples/data_ingestion/rdbms_connector.py`

```python
from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.io_spec.files import file_sink
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step


@step(inputs=("orders_raw",), outputs=("orders_curated",))
def transform_orders(rows): ...


extract = extract_step(
    name="extract_rdbms",
    source=rdbms_source(table="orders", database="/tmp/orders.db"),
    outputs=("orders_raw",),
    metadata={
        "resource.uri": "res://di-effect/examples/sql/common/examples/orders/orders_extract@v1",
        SQL_DIALECT: "mysql",
    },
)

load_ddb = load_step(
    name="load_ddb",
    inputs=("orders_curated",),
    sink=dolphindb_sink(database="dfs://warehouse", table="orders"),
)

load_csv = load_step(
    name="load_csv",
    inputs=("orders_curated",),
    sink=file_sink(path="/tmp/orders.csv", fmt="csv"),
)

spec = (
    pipeline("orders_rdbms_to_ddb_csv")
    .steps(
        extract,
        transform_orders,
        load_ddb,
        load_csv,
    )
    .build()
)
```


## PoC ETL Run (Minimal)

Run:

```text
RUN-80 examples.data_ingestion.rdbms_connector
```

Low-code runner:

```python
from di_effect_data.io_runtime import IOManager, run_pipeline_with_io
from di_effect_dataeng.io_connectors.registry import register_dolphindb_io
from di_effect_dataeng.io_connectors.registry import register_file_io
from di_effect_dataeng.io_connectors.registry import register_rdbms_io

io_manager = IOManager()
register_rdbms_io(io_manager)
register_dolphindb_io(io_manager)
register_file_io(io_manager)

run_pipeline_with_io(spec, io_manager)
```


## Execution Notes

- The PoC uses SQLite as a dependency-free stand-in for RDBMS; production uses MySQL/Postgres/MSSQL.
- `SQL_DIALECT = "mysql"` shows the intended SQL dialect for the script path.
- The DolphinDB sink writes to `sink.path` in the demo (file-backed fallback); production wiring
  injects a real `DolphinDbClient`.
- CDC + PIT are Stage 1 items; this PoC is the Stage 0 batch closure anchor.


## Evidence Bundle

- Example file: `examples/data_ingestion/rdbms_connector.py`
- Smoke test:
  `tests/integration/data_platform/test_data_platform_examples.py::test_rdbms_poc_example`
- Evidence artifacts: `plugin_inventory.json`, `connector_versions.json`

## Data Platform - Multi-Source Fusion PoC

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Multi-Source Fusion)](#poc-dsl-multi-source-fusion)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)


## Purpose

> **Goal**: Demonstrate multi-source fusion and reconciliation for A-share daily bars (RDBMS + CSV)
> before PIT merge.

This PoC is batch-first and illustrates a two-source extract (`source.type = rdbms` +
`source.type = file`) that merges overlapping records based on `updated_at`, then fans out to
DolphinDB and CSV sinks.


## Capability Statement

- Multiple extract steps feed a single transform (multi-input merge).
- `source.type = rdbms` + `source.table` + `source.params` describe SQL sources.
- `source.type = file` + `source.path` + `source.format` describe file sources.
- Fan-out sinks use `load_step` with `sink.type = dolphindb` and `sink.type = file`.
- Edges are inferred from `inputs/outputs`; explicit edges remain available for non-IO dependencies.


## PoC DSL (Multi-Source Fusion)

File: `examples/data_fusion/multi_source_fusion.py`

```python
from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.io_spec.files import file_sink, file_source
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step


@step(inputs=("bars_rdbms", "bars_csv"), outputs=("bars_fused",))
def merge_bars(rdbms_rows, csv_rows): ...


extract_rdbms = extract_step(
    name="extract_rdbms",
    source=rdbms_source(table="daily_bars", database="/tmp/a_share_daily_bars.db"),
    outputs=("bars_rdbms",),
    metadata={
        "resource.uri": "res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1",
        SQL_DIALECT: "mysql",
    },
)

extract_csv = extract_step(
    name="extract_csv",
    source=file_source(
        path="/tmp/a_share_daily_bars.csv",
        fmt="csv",
        params={"infer_types": True},
    ),
    outputs=("bars_csv",),
)

load_ddb = load_step(
    name="load_ddb",
    inputs=("bars_fused",),
    sink=dolphindb_sink(database="dfs://warehouse", table="a_share_daily_bars_fused"),
)

load_csv = load_step(
    name="load_csv",
    inputs=("bars_fused",),
    sink=file_sink(path="/tmp/a_share_daily_bars_fused.csv", fmt="csv"),
)

spec = (
    pipeline("a_share_daily_multi_source_fusion")
    .steps(extract_rdbms, extract_csv, merge_bars, load_ddb, load_csv)
    .build()
)
```


## PoC ETL Run (Minimal)

Run:

```text
RUN-80 examples.data_fusion.multi_source_fusion
```

Low-code runner:

```python
from di_effect_data.io_runtime import IOManager, run_pipeline_with_io
from di_effect_dataeng.io_connectors.registry import register_dolphindb_io
from di_effect_dataeng.io_connectors.registry import register_file_io
from di_effect_dataeng.io_connectors.registry import register_rdbms_io

io_manager = IOManager()
register_rdbms_io(io_manager)
register_file_io(io_manager)
register_dolphindb_io(io_manager)

run_pipeline_with_io(spec, io_manager)
```


## Execution Notes

- The PoC uses SQLite and CSV files as dependency-free stand-ins.
- `updated_at` chooses the latest record during merge (reconciliation step).
- Optional `faker` usage is guarded; static data is used when unavailable.
- PIT merge follows in the CDC/PIT section (05_PIT_CDC).


## Evidence Bundle

- Example file: `examples/data_fusion/multi_source_fusion.py`
- Smoke test:
  `tests/integration/data_platform/test_data_platform_examples.py::test_multi_source_fusion_example`
- When DolphinDB is enabled, include `plugin_inventory.json` and `connector_versions.json`.

## Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

- [Purpose](02_PURPOSE.md)

- [Scenario Snapshot](03_SCENARIO_SNAPSHOT.md)

- [End-to-End Flow](04_END_TO_END_FLOW.md)

- [Data Model (PIT + Factor)](05_DATA_MODEL_PIT_FACTOR.md)

- [Pipeline DSL (Python)](06_PIPELINE_DSL_PYTHON.md)

- [DolphinDB Script](07_DOLPHINDB_SCRIPT.md)

- [Execution (Docker + Env + Run)](08_EXECUTION_DOCKER_ENV_RUN.md)

- [Validation Checklist](10_VALIDATION_CHECKLIST.md)

- [Orchestration and Researcher Flow](11_ORCHESTRATION_AND_RESEARCHER_FLOW.md)

- [Evidence Bundle](12_EVIDENCE_BUNDLE.md)

## Purpose

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Goal**: Validate a full quant daily ETL path with overwrite writes, CDC + PIT zipper merge,
> DolphinDB factor computation, and CSV export.

This E2E scenario uses A-share daily snapshots landing in MySQL, derives CDC events, merges into a
PIT zipper table, calculates a cross-sectional factor in DolphinDB, and exports the factor to CSV.

## Scenario Snapshot

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

- Source: MySQL daily snapshots with overwrite writes (`REPLACE INTO`).

- CDC: snapshot diff produces create/update events with stable sequence.

- Binlog CDC (optional): `source.type=binlog` + `register_binlog_io` supports JSONL binlog ingestion
  with per-table `source.pk`.

- PIT: zipper table in DolphinDB (ODS) preserves point-in-time history with
  `valid_from_ts`/`valid_to_ts` as-of filters.

- Compute: DolphinDB `.dos` script calculates cross-sectional factor.

- Sink: factor results dumped to CSV, plus checkpoint + watermark artifacts.

- Fallback: when DolphinDB is disabled, factor is computed in Python and exported.

## End-to-End Flow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Make the batch flow explicit from snapshot to PIT to factor export.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([MySQL Snapshot]) --> Diff["CDC Diff"]
 Diff --> Zipper["PIT Merge"]
 Zipper --> Ods["Zipper ODS"]
 Ods --> Factor["Factor Calc"]
 Factor --> Csv["CSV Sink"]
 Ods --> Ddb["DolphinDB"]
 Factor --> Ddb
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#1e1b4b
 class Start step
 class Diff,Zipper,Ods,Factor,Csv,Ddb step
 class Start terminal
```

## Data Model (PIT + Factor)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Keep PIT zipper and factor schema aligned with the pipeline outputs.

| Table                               | Responsibility         | Notes                                                                                                            |
| ----------------------------------- | ---------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `dfs://ods/a_share_daily_zipper`    | PIT zipper history     | `pk`, `payload`, `valid_from_ts`, `valid_to_ts`, `is_current` (as-of via `valid_from_ts <= as_of < valid_to_ts`) |
| `dfs://factor/a_share_factor_daily` | Cross-sectional factor | `trade_date`, `symbol`, `ret`, `zscore`                                                                          |

Checkpoint + watermark artifacts are persisted alongside the run:

| Artifact                | Responsibility          | Notes                         |
| ----------------------- | ----------------------- | ----------------------------- |
| `cdc_checkpoint.json`   | Resume point for CDC    | last source + ingest position |
| `cdc_watermark.json`    | Job watermark           | event time + updated_at       |
| `factor_stats.json`     | Factor stats            | mean/sigma/count              |
| `quality_snapshot.json` | Snapshot quality report | row_count + schema checks     |
| `quality_factor.json`   | Factor quality report   | row_count + schema checks     |

## Pipeline DSL (Python)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Show the orchestration spec with CDC + PIT + factor sinks.

File: `examples/quant_scenarios/daily_factor_pipeline.py`

```python
spec = (
    pipeline(
        "a_share_daily_e2e",
        metadata={
            "partition.granularity": "day",
        },
        run_context=build_run_context(trade_date="2026-01-02"),
        require_run_context=True,
    )
    .schedule("@daily")
    .steps(
        extract,
        quality_snapshot,
        build_cdc,
        merge_zipper,
        compute_factor,
        quality_factor,
        load_zipper,
        load_factor_ddb,
        load_factor_csv,
    )
    .build()
)
```

## DolphinDB Script

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Capture the in-db factor logic and script submission entry point.

Resource URI: `res://di-effect/examples/ddb/examples/quant_scenarios/quant_factor_daily@v1`

```text
def calc_daily_factor_asof(td, source_table, target_table, as_of_ts) {
    as_of = as_of_ts
    if (as_of == "") {
        as_of = td + "T16:00:00"
    }
    t = select * from loadTable("dfs://ods", source_table)
        where trade_date = td and op != `d and valid_from_ts <= as_of and valid_to_ts > as_of
    if (rows(t) == 0) {
        return table(1:0, `trade_date`symbol`ret`zscore, [STRING, STRING, DOUBLE, DOUBLE])
    }
    t = select trade_date, symbol, (close / open - 1.0) as ret from t
    stats = select avg(ret) as mu, std(ret) as sigma from t
    t = select trade_date, symbol, ret, (ret - stats.mu[0]) / stats.sigma[0] as zscore from t
    tableInsert(loadTable("dfs://factor", target_table), t)
    return t
}

def calc_daily_factor(td, source_table, target_table) {
    return calc_daily_factor_asof(td, source_table, target_table, td + "T16:00:00")
}
```

> **Note**: The Python demo ensures the target table exists before invoking the script. If you
> register a DolphinDB function view, do so with admin privileges outside the demo.

Optional function view registration (admin console):

```text
createFunctionView('calc_daily_factor')
```

You can also register the as-of variant if you need explicit overrides:

```text
createFunctionView('calc_daily_factor_asof')
```

## Execution (Docker + Env + Run)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Provide a reproducible runbook for local E2E validation.

Start integration services (RUN-40; add `--profile heavy` for MSSQL/DolphinDB).

Env vars (minimum):

```text
DI_EFFECT_IT_MYSQL_HOST=host
DI_EFFECT_IT_MYSQL_USER=admin
DI_EFFECT_IT_MYSQL_PASSWORD=__SET_ME__
DI_EFFECT_IT_MYSQL_DATABASE=app_db
DI_EFFECT_IT_MYSQL_PORT=3306
```

Note: If required MySQL env vars are missing, the demo attempts to load
`.config/env/integration/.env.integration.local` (fallback
`.config/env/integration/.env.integration.example`).

Optional DolphinDB:

```text
DI_EFFECT_E2E_USE_DOLPHINDB=1
DI_EFFECT_IT_DOLPHINDB_URL=host:8848
DI_EFFECT_IT_DOLPHINDB_USER=admin
DI_EFFECT_IT_DOLPHINDB_PASSWORD=__SET_ME__
```

Note: the integration compose includes a DolphinDB bootstrap that switches the admin password to
`__SET_ME__`.

Optional artifacts:

```text
DI_EFFECT_E2E_KEEP_ARTIFACTS=1
DI_EFFECT_E2E_RESET_DOLPHINDB=1
DI_EFFECT_E2E_ARTIFACTS_DIR=/abs/path/to/var/artifacts/e2e
```

Optional PIT as-of override:

```text
RunContext drives as-of determinism; override by building a custom run_context:

python - <<'PY'
import logging
from pathlib import Path

from examples.quant_scenarios.daily_factor_pipeline import _build_quant_daily_pipeline
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

logging.basicConfig(level='INFO', format='%(message)s')
logger = logging.getLogger(__name__)

run_context = build_run_context(trade_date='2026-01-02', as_of_ts='2026-01-02T15:00:00')
spec = _build_quant_daily_pipeline(
    checkpoint_path=Path('var/artifacts/e2e/<trade_date>/snapshot_checkpoint.json'),
    trade_date='2026-01-02',
    run_context=run_context,
)
logger.info(spec.run_context)
PY
```

Run the demo:

```text
RUN-80 examples.quant_scenarios.daily_factor_pipeline
```

## Execution Record (Local)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Capture an actual run with inputs and outputs.

- **Date**: 2026-02-03 (local)
- **Trade date**: 2026-01-02
- **Artifacts dir**: `var/artifacts/e2e/<trade_date>/` Command (with env):

```text
DI_EFFECT_IT_MYSQL_HOST=host
DI_EFFECT_IT_MYSQL_USER=admin
DI_EFFECT_IT_MYSQL_PASSWORD=__SET_ME__
DI_EFFECT_IT_MYSQL_DATABASE=app_db
DI_EFFECT_IT_MYSQL_PORT=3306
DI_EFFECT_E2E_USE_DOLPHINDB=1
DI_EFFECT_IT_DOLPHINDB_URL=host:8848
DI_EFFECT_IT_DOLPHINDB_USER=admin
DI_EFFECT_IT_DOLPHINDB_PASSWORD=__SET_ME__
DI_EFFECT_E2E_KEEP_ARTIFACTS=1
DI_EFFECT_E2E_ARTIFACTS_DIR=var/artifacts/e2e
RUN-80 examples.quant_scenarios.daily_factor_pipeline
```

Result (stdout):

```text
name: a_share_daily_e2e
rows_in: 6
cdc_events: 4
zipper_rows: 9
factor_rows: 5
as_of_ts: 2026-01-02T16:00:00
sinks_written: {'zipper': True, 'factor_csv': True, 'checkpoint': True, 'watermark': True, 'quality_snapshot': True, 'quality_factor': True}
dolphindb: {'enabled': False, 'error': None}
```

Artifacts produced:

```text
a_share_daily_zipper.json
a_share_factor_daily.csv
a_share_factor_daily.json
cdc_checkpoint.json
cdc_watermark.json
factor_stats.json
quality_snapshot.json
quality_factor.json
script_registry.json
snapshot_checkpoint.json
zipper_state.json
```

Notes:

- DolphinDB runtime was not enabled in the Python 3.13 run because the `dolphindb` package is
  unavailable for that interpreter; the demo fell back to the Python factor path.

## Execution Record (Py312 + DolphinDB)

- **Date**: 2026-02-03 (local)
- **Python**: 3.12
- **Trade date**: 2026-01-02
- **Artifacts dir**: `var/artifacts/e2e/py312/<trade_date>/` Command (conda env `py312`; RUN-21 with
  `--include-e2e`):

```text
DI_EFFECT_IT_MYSQL_HOST=host
DI_EFFECT_IT_MYSQL_USER=admin
DI_EFFECT_IT_MYSQL_PASSWORD=__SET_ME__
DI_EFFECT_IT_MYSQL_DATABASE=app_db
DI_EFFECT_IT_MYSQL_PORT=3306
DI_EFFECT_E2E_USE_DOLPHINDB=1
DI_EFFECT_IT_DOLPHINDB_URL=host:8848
DI_EFFECT_IT_DOLPHINDB_USER=admin
DI_EFFECT_IT_DOLPHINDB_PASSWORD=__SET_ME__
DI_EFFECT_E2E_KEEP_ARTIFACTS=1
DI_EFFECT_E2E_ARTIFACTS_DIR=var/artifacts/e2e/py312
RUN-21 --include-e2e
```

Result (stdout):

```text
name: a_share_daily_e2e
rows_in: 6
cdc_events: 4
zipper_rows: 9
factor_rows: 5
as_of_ts: 2026-01-02T16:00:00
sinks_written: {'zipper': True, 'factor_csv': True, 'checkpoint': True, 'watermark': True, 'quality_snapshot': True, 'quality_factor': True}
dolphindb: {'enabled': True, 'error': None}
```

## Validation Checklist

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

- `rows_in` = 6 daily rows after overwrite + insert.

- `cdc_events` = 4 (3 updates + 1 create).

- `zipper_rows` = 9 (baseline + updates in zipper history).

- `factor_rows` = 5 (as-of at 16:00 with no look-ahead).

- `as_of_ts` = `2026-01-02T16:00:00` by default (override via env).

- CSV + checkpoint + watermark outputs exist.

- Quality reports (`quality_snapshot`, `quality_factor`) are `ok=true`.

- If DolphinDB is enabled, `dolphindb.enabled` is true and `dolphindb.error` is empty.

## Orchestration and Researcher Flow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Show Airflow scheduling export and `.dos` script submission.

Airflow export (dict):

```python
from di_effect_orchestration.airflow import AirflowAdapter

adapter = AirflowAdapter()
payload = adapter.export(spec)
```

Airflow DAG (local docker):

- Compose: `tools/airflow/docker-compose.airflow.yml` (RUN-28)
- DAG file: `tools/airflow/dags/quant_daily_dag.py`
- Default URL: `http://host:8080` (admin/SET_ME)
- MySQL dependency: start RUN-33 (integration stack) so `mysql` + `mysql-bootstrap` create
  `admin`/`app` users; override `DI_EFFECT_IT_MYSQL_*` for external DBs.
- Airflow metadata DB: RUN-33 provides `postgres` (LocalExecutor + Postgres).
- Airflow 3 runtime (API server replaces the previous webserver).
- DolphinDB is off by default in the Airflow compose; set `DI_EFFECT_E2E_USE_DOLPHINDB=1` only when
  RUN-40 is started with `--profile heavy`.

The DAG is compiled from a PipelineSpec (SSOT) via the Airflow adapter and uses the compiled plan
order (topological). For the fine-grained run, each step is executed as a task (XCom-backed):

```python
from di_effect_orchestration.airflow import AirflowAdapter
from examples.quant_scenarios.daily_factor_pipeline import (
    _build_quant_daily_airflow_pipeline,
)
from examples.quant_scenarios.daily_factor_pipeline import _run_quant_daily_airflow_step

spec = _build_quant_daily_airflow_pipeline()


def task_factory(_spec, step, _payload):
    return {
        "python_callable": _run_quant_daily_airflow_step,
        "op_kwargs": {"step_name": step.name},
    }


dag = AirflowAdapter(export_format="dag", task_factory=task_factory).export(spec)
```

Fine-grained XCom strategy:

- Default XCom size cap: 48 KB (`DI_EFFECT_AIRFLOW_XCOM_MAX_BYTES`).
- Larger payloads are externalized to files under
  `var/artifacts/e2e/airflow/<trade_date>/xcom/<run_id>/`.
- Optional override directory: `DI_EFFECT_AIRFLOW_XCOM_EXTERNAL_DIR`.
- Optional cleanup: `DI_EFFECT_AIRFLOW_XCOM_TTL_HOURS` (remove older run dirs).
- References are stored in XCom and materialized on downstream tasks.

Fine-grained compilation (other orchestrators):

- Dagster: `tools/dagster/flows/repo.py` compiles each step into an op based on `PipelineSpec`.
- Prefect: `tools/prefect/flows/quant_daily_flow.py` compiles each step into a task and sets
  dependencies.
- DolphinScheduler: `tools/dolphinscheduler/flows/quant_daily_export.py` exports a fine-grained
  payload with tasks + edges.

Run (local):

- Bring up Airflow stack (RUN-28).
- Pause/unpause/trigger DAG `a_share_daily_factor` via RUN-26 (preferred) or RUN-29.
- Use `airflow dags list --local` to avoid duplicate rows (Airflow 3 retains multiple serialized DAG
  versions).
- Airflow enforces unique `(dag_id, logical_date)`; choose a new `--logical-date` or use
  `RUN-26 --replace` to clear the old run before re-triggering.
- If you see `Logical date is in future`, pass a UTC logical date or include an explicit offset
  (example: `--logical-date 2026-02-10T01:58:03+00:00`).
- For CLI-triggered runs, use `RUN-26 --wait --check-artifacts` to block until the run reaches a
  terminal state and verify outputs.
- If you see `Access denied for user 'app'`, rerun `mysql-bootstrap` (RUN-33) or switch
  `DI_EFFECT_IT_MYSQL_USER=admin`.

## Troubleshooting (MySQL auth)

- Symptom: `Access denied for user 'app'@...` in Airflow task logs.
- Fix: run RUN-42 to recreate MySQL users, then confirm
  `DI_EFFECT_IT_MYSQL_USER`/`DI_EFFECT_IT_MYSQL_PASSWORD` match
  `.config/env/integration/.env.integration.local`.
- Local workaround: use `DI_EFFECT_IT_MYSQL_USER=admin` for the integration stack defaults.
- If you changed env or compose settings, restart the Airflow container so the updated
  `DI_EFFECT_IT_MYSQL_*` values are loaded.

Logs + artifacts:

- Logs: `/opt/airflow/logs/dag_id=a_share_daily_factor`
- Artifacts: `var/artifacts/e2e/airflow/<trade_date>/`

Researcher script registry (emits `script_registry.json`):

```python
from examples.quant_scenarios.daily_factor_pipeline import _register_scripts

_register_scripts(base_dir)
```

## Evidence Bundle

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

- Example: `examples/quant_scenarios/daily_factor_pipeline.py`

- SQL: `res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1`

- DolphinDB script: `res://di-effect/examples/ddb/examples/quant_scenarios/quant_factor_daily@v1`

- E2E test: `tests/e2e/data_platform/test_quant_daily_e2e.py::test_quant_daily_e2e_example`

- Local evidence: `var/evidence/run_20260209_daily_snapshot_v6/examples/data-platform-examples.log`

- When DolphinDB is enabled, include `plugin_inventory.json` and `connector_versions.json`.

## Run Evidence (Local Airflow 3, 2026-02-09)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Capture a concrete run with artifacts and counts.

Run metadata:

- Airflow: `3.1.6` (api-server + dag-processor)
- DAG run: `manual__20260209_airflow_e2e`
- Trade date: `2026-02-09`
- Airflow tasks (fine-grained): `seed_mysql_snapshot` -> `extract_mysql_snapshot` ->
  `quality_snapshot` -> `build_cdc` -> `merge_zipper` -> `load_zipper_ddb` -> `compute_factor` ->
  `quality_factor` -> `load_factor_csv` -> `cleanup_xcom`

Task outputs:

- CDC: `zipper_rows=9` (5 baseline + 4 CDC events)
- Factor: `factor_rows=5`, `factor_csv=True`, `factor_stats.count=5`

DolphinDB counts:

- DolphinDB disabled (`DI_EFFECT_E2E_USE_DOLPHINDB=0`).

Artifacts:

- `var/artifacts/e2e/airflow/<trade_date>/cdc_checkpoint.json`
- `var/artifacts/e2e/airflow/<trade_date>/cdc_watermark.json`
- `var/artifacts/e2e/airflow/<trade_date>/a_share_factor_daily.csv`
- `var/artifacts/e2e/airflow/<trade_date>/factor_stats.json`
- `var/artifacts/e2e/airflow/<trade_date>/quality_snapshot.json`
- `var/artifacts/e2e/airflow/<trade_date>/quality_factor.json`
- `var/artifacts/e2e/airflow/<trade_date>/snapshot_checkpoint.json`
- `var/artifacts/e2e/airflow/<trade_date>/zipper_state.json`

Note: XCom externalization only triggers when payloads exceed `DI_EFFECT_AIRFLOW_XCOM_MAX_BYTES`.

Sample factor CSV:

```text
ret,symbol,zscore,trade_date
0.027184852023954598,000001.SZ,1.9384614106464682,2026-02-09
0.007290838862296534,000300.SH,-0.13018892458529177,2026-02-09
0.005189165716767086,300750.SZ,-0.34872838274883144,2026-02-09
0.00018743264139442495,600000.SH,-0.8688264001288039,2026-02-09
0.0028619774802063347,600519.SH,-0.5907177031835411,2026-02-09
```

## Data Platform - Quant Daily E2E

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Section Index

This document is split into focused sections:

- [Contents](11_QUANT_DAILY_E2E/01_CONTENTS.md)
- [Purpose](11_QUANT_DAILY_E2E/02_PURPOSE.md)
- [Scenario Snapshot](11_QUANT_DAILY_E2E/03_SCENARIO_SNAPSHOT.md)
- [End-to-End Flow](11_QUANT_DAILY_E2E/04_END_TO_END_FLOW.md)
- [Data Model (PIT + Factor)](11_QUANT_DAILY_E2E/05_DATA_MODEL_PIT_FACTOR.md)
- [Pipeline DSL (Python)](11_QUANT_DAILY_E2E/06_PIPELINE_DSL_PYTHON.md)
- [DolphinDB Script](11_QUANT_DAILY_E2E/07_DOLPHINDB_SCRIPT.md)
- [Execution (Docker + Env + Run)](11_QUANT_DAILY_E2E/08_EXECUTION_DOCKER_ENV_RUN.md)
- [Execution Record (Local)](11_QUANT_DAILY_E2E/09_EXECUTION_RECORD_LOCAL.md)
- [Validation Checklist](11_QUANT_DAILY_E2E/10_VALIDATION_CHECKLIST.md)
- [Orchestration and Researcher Flow](11_QUANT_DAILY_E2E/11_ORCHESTRATION_AND_RESEARCHER_FLOW.md)
- [Evidence Bundle](11_QUANT_DAILY_E2E/12_EVIDENCE_BUNDLE.md)
- [Run Evidence (Local Airflow 3,
  2026-02-09)](11_QUANT_DAILY_E2E/13_RUN_EVIDENCE_LOCAL_AIRFLOW_3_2026_02_09.md)

For cross-links and navigation, use the section index above.

## Data Platform - Memmap IO PoC

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Memmap IO)](#poc-dsl-memmap-io)
- [PoC DSL (DolphinDB -> Memmap Dir)](#poc-dsl-dolphindb---memmap-dir)
- [PoC Run (Minimal)](#poc-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)


## Purpose

> **Goal**: Show that NumPy memmap can be used as a source and sink via metadata.

This PoC proves low-code ETL from a memmap-backed dataset, using the same DSL and IO runtime as
other connectors.


## Capability Statement

- Memmap is expressed as `source.type=memmap` and `sink.type=memmap`.
- Required metadata: `memmap.dtype` + `memmap.shape`, plus `source.path` or `sink.path`.
- IO integration is provided via `di_effect_data.memmap.io.register_memmap_io`.
- The DSL stays unchanged; only metadata and IO handlers vary.
- `memmap.layout=dir` enables directory layouts with multiple shard files and a manifest.
- DolphinDB tables can map to memmap directories by emitting array-like payloads and writing to a
  `dir` layout.


## PoC DSL (Memmap IO)

File: `examples/data_ingestion/memmap_storage.py`

```python
from di_effect_data.memmap.steps import memmap_source_step, memmap_sink_step
from di_effect_data.pipeline.steps import pipeline, step


@step(inputs=("raw",), outputs=("scaled",))
def scale_array(data):
    return data * 2.0


extract = memmap_source_step(
    name="extract_memmap",
    path="/tmp/input.dat",
    dtype="float32",
    shape=(4, 3),
    outputs=("raw",),
)
load = memmap_sink_step(
    name="load_memmap",
    path="/tmp/output.dat",
    dtype="float32",
    shape=(4, 3),
    inputs=("scaled",),
)

spec = pipeline("memmap_etl").steps(extract, scale_array, load).build()
```

Expected Mermaid diagram:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Extract["Extract memmap"] --> Scale["Scale array"] --> Load["Load memmap"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Extract,Scale,Load step
```


## PoC DSL (DolphinDB -> Memmap Dir)

File: `examples/data_ingestion/dolphindb_timeseries.py`

```python
from di_effect_data.io_spec.dolphindb import dolphindb_source
from di_effect_data.memmap.steps import memmap_sink_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step


@step(inputs=("factors_raw",), outputs=("factors_scaled",))
def scale_factors(rows):
    return rows * 2.0


extract = dolphindb_source(
    resource_uri="res://di-effect/examples/ddb/examples/read_factors@v1",
    target_table="factor_snapshot",
    database="dfs://warehouse",
)

load = memmap_sink_step(
    name="load_memmap_dir",
    path="/tmp/factor_memmap",
    dtype="float32",
    shape=(2, 3),
    inputs=("factors_scaled",),
    layout="dir",
    shard_rows=2,
    files=("part-0000.dat", "part-0001.dat", "part-0002.dat"),
    manifest="factors.manifest.json",
)

spec = pipeline("a_share_ddb_to_memmap_dir").steps(extract, scale_factors, load).build()
```

Memmap dir layout (concept):

```text
/tmp/factor_memmap/
  part-0000.dat
  part-0001.dat
  part-0002.dat
  factors.manifest.json
```

Manifest (example):

```json
{
  "version": 1,
  "layout": "dir",
  "dtype": "float32",
  "shape": [2, 3],
  "order": "C",
  "offset": 0,
  "shard_rows": 2,
  "rows_total": 6,
  "files": ["part-0000.dat", "part-0001.dat", "part-0002.dat"]
}
```


## PoC Run (Minimal)

Run:

```text
RUN-80 examples.data_ingestion.memmap_storage
```

The PoC uses:

- `di_effect_data.memmap.io.register_memmap_io` to bind handlers to `IOManager`.
- `memmap.*` metadata to describe dtype, shape, and open mode.
- A low-code runner (`run_pipeline_with_io`) to execute the pipeline.
- Optional DolphinDB source registration with a stub reader (no live cluster required).


## Execution Notes

- This example requires NumPy; the PoC exits early if NumPy is unavailable.
- Memmap is file-backed; do not resize the array after creation.
- For large datasets, keep transformations streaming or chunked.
- `memmap.layout=dir` writes a manifest (`memmap.manifest`) and multiple shard files.
- `memmap.shard.rows` controls row-based chunking; `memmap.shape[0]` must match shard rows.
- A DolphinDB table can map to a memmap directory by providing a fixed row/column shape and shard
  size.


## Evidence Bundle

- Example file: `examples/data_ingestion/memmap_storage.py`
- Example file: `examples/data_ingestion/dolphindb_timeseries.py`
- Smoke test:
  `tests/integration/data_platform/test_data_platform_examples.py::test_memmap_poc_example`
- Smoke test:
  `tests/integration/data_platform/test_data_platform_examples.py::test_dolphindb_memmap_poc_example`
- DSL policy keys: `memmap.*`, `source.*`, `sink.*` in
  `docs/ssot/guides/data-platform/90_APPENDIX.md`
- Local run evidence:
  `var/evidence/run_20260209_daily_snapshot_v6/examples/data-platform-examples.log`
- When DolphinDB is enabled, include `plugin_inventory.json` and `connector_versions.json`.

## Data Platform - Connectors and IO - A-Share Mid/Low-Frequency Quant Scenario

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Connectors and IO](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Why this scenario](#why-this-scenario)
- [Example Coverage](#example-coverage)
- [Pipeline Outline (Daily + Fundamentals PIT)](#pipeline-outline-daily--fundamentals-pit)
- [Evidence](#evidence)


## Why this scenario

Target audience is a large internal quant platform (A-share, mid/low frequency). We prioritize:

- Daily/minute bars as the primary research surface.
- Fundamental three-statement data with publish dates (PIT).
- Research -> backtest -> live order handoff in one pipeline.


## Example Coverage

- Daily + fundamentals PIT + factor + backtest + orders:
  - `examples/quant_scenarios/fundamental_pit.py`
- Minute bar intraday features:
  - `examples/quant_scenarios/minute_bars.py`
- Optional tick/snapshot microstructure:
  - `examples/quant_scenarios/tick_snapshot.py`

These are not abstract demos; they emulate a realistic A-share workflow.


## Pipeline Outline (Daily + Fundamentals PIT)

1. Extract daily bars from RDBMS (MySQL-style).
1. Extract income/balance/cashflow tables.
1. Merge statements into a unified fundamentals view.
1. Build PIT validity windows by announcement date.
1. Compute daily factors using PIT lookup.
1. Run quality checks (row count + schema + drift).
1. Backtest (simple top-1 signal).
1. Emit orders for execution handoff.
1. Persist factors and orders (CSV + DolphinDB sink).
1. Emit governance artifacts (data map + catalog + audit).


## Evidence

The smoke test `tests/integration/data_platform/test_data_platform_examples.py` validates:

- PIT rows and factor rows exist.
- Backtest and order artifacts are produced.
- Mermaid graph shows the intended edges.
- Quality reports are OK for prices and factors.
- Data map / OpenLineage payloads are generated.
- When DolphinDB is enabled, include `plugin_inventory.json` and `connector_versions.json`.

## CSV Options and Dialect Model

- **Doc ID**: DOC-DATA-046
- **Status**: Active
- **Owner**: Architecture Committee
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)

> **Section Goal**: Define a single SSOT for CSV read/write parameters across engines.

CSV options are normalized once and then mapped into stdlib `csv`, pandas, and polars. This avoids
per-engine drift and guarantees consistent behavior.

## CSVOptions (SSOT)

> **Section Goal**: Provide a stable, engine-neutral schema.

| Field              | Default | Purpose              | Notes                       |
| ------------------ | ------- | -------------------- | --------------------------- |
| `delimiter`        | `,`     | Column separator     | Single char                 |
| `quotechar`        | `"`     | String quote         | Single char                 |
| `escapechar`       | `\\`    | Escape char          | Single char                 |
| `quoting`          | `none`  | Quoting mode         | none/minimal/all/nonnumeric |
| `doublequote`      | `true`  | Quote escaping       | stdlib csv                  |
| `skipinitialspace` | `false` | Trim after delimiter | stdlib csv                  |
| `lineterminator`   | `\n`    | Line break           | LF only                     |
| `strict`           | `false` | Strict parse         | stdlib csv                  |
| `fieldnames`       | `null`  | Fixed headers        | Optional                    |
| `extrasaction`     | `raise` | Extra keys policy    | stdlib writer only          |
| `restval`          | `''`    | Fill missing values  | stdlib writer only          |

Rules:

- `delimiter`/`quotechar`/`escapechar` are single characters.
- When `quoting=none`, `escapechar` is required.
- Defaults are safe for embedded commas and deterministic output.


## Mapping to Engines

> **Section Goal**: Preserve behavior across stdlib, pandas, and polars.

| CSVOptions         | stdlib `csv`       | pandas             | polars            |
| ------------------ | ------------------ | ------------------ | ----------------- |
| `delimiter`        | `delimiter`        | `sep`              | `separator`       |
| `quotechar`        | `quotechar`        | `quotechar`        | `quote_char`      |
| `escapechar`       | `escapechar`       | `escapechar`       | `escape_char`     |
| `quoting`          | `quoting`          | `quoting`          | `quoting`         |
| `doublequote`      | `doublequote`      | `doublequote`      | `double_quote`    |
| `skipinitialspace` | `skipinitialspace` | `skipinitialspace` | N/A               |
| `lineterminator`   | `lineterminator`   | `lineterminator`   | `line_terminator` |
| `strict`           | `strict`           | N/A                | N/A               |

Notes:

- Some engines do not support `strict`, `extrasaction`, or `restval`; preserve them in metadata.
- Use adapter-specific fallbacks when a field is unsupported.


## Financial Data Defaults

> **Section Goal**: Provide sane defaults for quant workflows.

Recommended defaults:

- `quoting=none`
- `escapechar=\\`
- `lineterminator=\n`
- `delimiter=,`

Rationale:

- Deterministic output for hash-based pipelines.
- Safely handles embedded commas in text fields.
- Compatible with high-volume minute bars and day bars.


## Example

```python
from di_effect_data.io_spec.files import file_source
from di_effect_data.pipeline.steps import extract_step

extract_step(
    name="extract_daily",
    source=file_source(
        path="/data/daily.csv",
        fmt="csv",
        params={
            "csv.quoting": "none",
            "csv.escapechar": "\\",
            "csv.delimiter": ",",
        },
    ),
    outputs=("bars_daily",),
)
```


## Version History

| Version | Date       | Notes                            |
| ------- | ---------- | -------------------------------- |
| 0.1     | 2026-02-05 | Initial CSVOptions SSOT baseline |

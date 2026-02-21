# Data Platform - Connectors and IO - Distributed Compute

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-10
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Contents

- [Compute and DataFrame Integrations](#compute-and-dataframe-integrations)
- [Distributed Result Boundaries](#distributed-result-boundaries)
- [Data Flow Mapping - Dask/Ray/Polars/Arrow](#data-flow-mapping---daskraypolarsarrow)
- [Data Carrier Patterns - Quick](#data-carrier-patterns---quick)
- [Distributed Retry and Idempotency](#distributed-retry-and-idempotency)
- [Distributed Execution Cheatsheet](#distributed-execution-cheatsheet)

______________________________________________________________________

## Compute and DataFrame Integrations

> **Goal**: Make Dask, Ray, Polars, and Arrow first-class extensions without changing core.

Key takeaways:

- Dask/Ray are adapter-driven; Polars/Arrow are IO/Schema-driven.
- Results stay small; large data is materialized as datasets.
- Schema validation stays external and versioned.

### Integration Matrix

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

df = read_csv('data.csv')  # pandas or polars (if installed)
write_csv(df, 'snapshot.csv', index=False)

table = read_parquet('data.parquet')  # pyarrow fallback if installed
write_parquet(table, 'snapshot.parquet')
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

______________________________________________________________________

## Distributed Result Boundaries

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

______________________________________________________________________

## Data Flow Mapping - Dask/Ray/Polars/Arrow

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

______________________________________________________________________

## Data Carrier Patterns - Quick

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
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

______________________________________________________________________

## Distributed Retry and Idempotency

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

```yaml
pipeline:
  metadata:
    sla.max_duration_s: 900
steps:
  - name: extract_orders
    retries: 0
    metadata:
      sql.params:
        retry_profile: fast
```

Retry budget decision (SLA vs cost):

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

______________________________________________________________________

## Distributed Execution Cheatsheet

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
    mode: str = 'batch'
    metadata: PMap[str, object] = field(factory=pmap, converter=pmap)
```

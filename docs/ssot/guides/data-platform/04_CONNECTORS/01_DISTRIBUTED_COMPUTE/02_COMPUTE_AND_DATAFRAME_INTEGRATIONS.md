# Compute and DataFrame Integrations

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

# Data Platform - Memmap IO PoC

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Connectors](../connectors.md)
- **Back**: [Connectors](../connectors.md)

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Memmap IO)](#poc-dsl-memmap-io)
- [PoC DSL (DolphinDB -> Memmap Dir)](#poc-dsl-dolphindb---memmap-dir)
- [PoC Run (Minimal)](#poc-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

______________________________________________________________________

## Purpose

> **Goal**: Show that NumPy memmap can be used as a source and sink via metadata.

This PoC proves low-code ETL from a memmap-backed dataset, using the same DSL and IO runtime as
other connectors.

______________________________________________________________________

## Capability Statement

- Memmap is expressed as `source.type=memmap` and `sink.type=memmap`.
- Required metadata: `memmap.dtype` + `memmap.shape`, plus `source.path` or `sink.path`.
- IO integration is provided via `di_effect_data.memmap.io.register_memmap_io`.
- The DSL stays unchanged; only metadata and IO handlers vary.
- `memmap.layout=dir` enables directory layouts with multiple shard files and a manifest.
- DolphinDB tables can map to memmap directories by emitting array-like payloads and writing to a
  `dir` layout.

______________________________________________________________________

## PoC DSL (Memmap IO)

File: [`examples/data_ingestion/memmap_storage.py`](../../../../examples/data_ingestion/memmap_storage.py)

```python
from di_effect_data.memmap.steps import memmap_source_step, memmap_sink_step
from di_effect_data.pipeline.steps import pipeline, step


@step(inputs=("raw",), outputs=("scaled",))
def scale_array(data):
    return data * 2.0


extract = memmap_source_step(
    name="extract_memmap",
    path="var/data/examples/input.dat",
    dtype="float32",
    shape=(4, 3),
    outputs=("raw",),
)
load = memmap_sink_step(
    name="load_memmap",
    path="var/data/examples/output.dat",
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

______________________________________________________________________

## PoC DSL (DolphinDB -> Memmap Dir)

File: [`examples/data_ingestion/dolphindb_timeseries.py`](../../../../examples/data_ingestion/dolphindb_timeseries.py)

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
    path="var/data/examples/factor_memmap",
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
var/data/examples/factor_memmap/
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

______________________________________________________________________

## PoC Run (Minimal)

Run:

Canonical example runner: [RUN-80](../../reference/runbook-registry.md) with module
`examples.data_ingestion.memmap_storage`.

```text
RUN-80 examples.data_ingestion.memmap_storage
```

The PoC uses:

- `di_effect_data.memmap.io.register_memmap_io` to bind handlers to `IOManager`.
- `memmap.*` metadata to describe dtype, shape, and open mode.
- A low-code runner (`run_pipeline_with_io`) to execute the pipeline.
- Optional DolphinDB source registration with a stub reader (no live cluster required).

______________________________________________________________________

## Execution Notes

- This example requires NumPy; the PoC exits early if NumPy is unavailable.
- Memmap is file-backed; do not resize the array after creation.
- For large datasets, keep transformations streaming or chunked.
- `memmap.layout=dir` writes a manifest (`memmap.manifest`) and multiple shard files.
- `memmap.shard.rows` controls row-based chunking; `memmap.shape[0]` must match shard rows.
- A DolphinDB table can map to a memmap directory by providing a fixed row/column shape and shard
  size.

______________________________________________________________________

## Evidence Bundle

- Example file: [`examples/data_ingestion/memmap_storage.py`](../../../../examples/data_ingestion/memmap_storage.py)
- Example file: [`examples/data_ingestion/dolphindb_timeseries.py`](../../../../examples/data_ingestion/dolphindb_timeseries.py)
- Smoke test:
  [`tests/integration/data_platform/test_data_platform_examples.py::test_memmap_poc_example`](../../../../tests/integration/data_platform/test_data_platform_examples.py)
- Smoke test:
  [`tests/integration/data_platform/test_data_platform_examples.py::test_dolphindb_memmap_poc_example`](../../../../tests/integration/data_platform/test_data_platform_examples.py)
- DSL policy keys: `memmap.*`, `source.*`, `sink.*` in [Policy DSL - Metadata
  Keys](../appendix.md#policy-dsl---metadata-keys)
- Local run evidence:
  `var/evidence/run_20260209_daily_snapshot_v6/examples/data-platform-examples.log`
- When DolphinDB is enabled, include `plugin_inventory.json` and `connector_versions.json`.

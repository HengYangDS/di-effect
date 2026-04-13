# Data Platform - Multi-Source Fusion PoC

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Connectors](../connectors.md)
- **Back**: [Connectors](../connectors.md)

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Multi-Source Fusion)](#poc-dsl-multi-source-fusion)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

______________________________________________________________________

## Purpose

> **Goal**: Demonstrate multi-source fusion and reconciliation for A-share daily bars (RDBMS + CSV)
> before PIT merge.

This PoC is batch-first and illustrates a two-source extract (`source.type = rdbms` +
`source.type = file`) that merges overlapping records based on `updated_at`, then fans out to
DolphinDB and CSV sinks.

______________________________________________________________________

## Capability Statement

- Multiple extract steps feed a single transform (multi-input merge).
- `source.type = rdbms` + `source.table` + `source.params` describe SQL sources.
- `source.type = file` + `source.path` + `source.format` describe file sources.
- Fan-out sinks use `load_step` with `sink.type = dolphindb` and `sink.type = file`.
- Edges are inferred from `inputs/outputs`; explicit edges remain available for non-IO dependencies.

______________________________________________________________________

## PoC DSL (Multi-Source Fusion)

File: [`examples/data_fusion/multi_source_fusion.py`](../../../../examples/data_fusion/multi_source_fusion.py)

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
    source=rdbms_source(
        table="daily_bars", database="var/data/examples/a_share_daily_bars.db"
    ),
    outputs=("bars_rdbms",),
    metadata={
        "resource.uri": "res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1",
        SQL_DIALECT: "mysql",
    },
)

extract_csv = extract_step(
    name="extract_csv",
    source=file_source(
        path="var/data/examples/a_share_daily_bars.csv",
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
    sink=file_sink(path="var/data/examples/a_share_daily_bars_fused.csv", fmt="csv"),
)

spec = (
    pipeline("a_share_daily_multi_source_fusion")
    .steps(extract_rdbms, extract_csv, merge_bars, load_ddb, load_csv)
    .build()
)
```

______________________________________________________________________

## PoC ETL Run (Minimal)

Run:

Canonical example runner: [RUN-80](../../reference/runbook-registry.md) with module
`examples.data_fusion.multi_source_fusion`.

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

______________________________________________________________________

## Execution Notes

- The PoC uses SQLite and CSV files as dependency-free stand-ins.
- `updated_at` chooses the latest record during merge (reconciliation step).
- Optional `faker` usage is guarded; static data is used when unavailable.
- PIT merge follows in the CDC/PIT section ([pit-cdc.md](../pit-cdc.md)).

______________________________________________________________________

## Evidence Bundle

- Example file: [`examples/data_fusion/multi_source_fusion.py`](../../../../examples/data_fusion/multi_source_fusion.py)
- Smoke test:
  [`tests/integration/data_platform/test_data_platform_examples.py::test_multi_source_fusion_example`](../../../../tests/integration/data_platform/test_data_platform_examples.py)
- When DolphinDB is enabled, include `plugin_inventory.json` and `connector_versions.json`.

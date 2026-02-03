# Data Platform - Multi-Source Fusion PoC

Part of the Data Platform guide. Index: [../README.md](../README.md)<br>
Section Index: [README.md](README.md)<br>
Back: [../../README.md](../../README.md)<br>
Spec/Plan/Runner: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)<br>

---

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Multi-Source Fusion)](#poc-dsl-multi-source-fusion)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

## Purpose

> **Goal**: Demonstrate multi-source fusion and reconciliation (RDBMS + CSV) before PIT merge.

This PoC is batch-first and illustrates a two-source extract
(`source.type = rdbms` + `source.type = file`) that merges overlapping
records based on `updated_at`, then fans out to DolphinDB and CSV sinks.

## Capability Statement

- Multiple extract steps feed a single transform (multi-input merge).
- `source.type = rdbms` + `source.table` + `source.params` describe SQL sources.
- `source.type = file` + `source.path` + `source.format` describe file sources.
- Fan-out sinks use `load_step` with `sink.type = dolphindb` and `sink.type = file`.
- Edges are explicit to model merge and fan-out topology.

## PoC DSL (Multi-Source Fusion)

File: `examples/data_platform/multi_source_fusion_poc.py`

```python
from di_effect_data.pipeline import extract_step, load_step, pipeline, step

@step(inputs=('orders_rdbms', 'orders_csv'), outputs=('orders_fused',))
def merge_sources(rdbms_rows, csv_rows):
    ...

extract_rdbms = extract_step(
    name='extract_rdbms',
    source={'type': 'rdbms', 'table': 'orders', 'params': {'database': '/tmp/orders.db'}},
    outputs=('orders_rdbms',),
    metadata={'sql.path': '/tmp/orders.sql', 'sql.dialect': 'mysql'},
)

extract_csv = extract_step(
    name='extract_csv',
    source={'type': 'file', 'path': '/tmp/orders.csv', 'format': 'csv'},
    outputs=('orders_csv',),
)

load_ddb = load_step(
    name='load_ddb',
    inputs=('orders_fused',),
    sink={'type': 'dolphindb', 'database': 'dfs://warehouse', 'table': 'orders_fused'},
)

load_csv = load_step(
    name='load_csv',
    inputs=('orders_fused',),
    sink={'type': 'file', 'path': '/tmp/orders_fused.csv', 'format': 'csv'},
)

spec = (
    pipeline('orders_multi_source_fusion')
    .steps(extract_rdbms, extract_csv, merge_sources, load_ddb, load_csv)
    .edges(
        ('extract_rdbms', 'merge_sources'),
        ('extract_csv', 'merge_sources'),
        ('merge_sources', 'load_ddb'),
        ('merge_sources', 'load_csv'),
    )
    .build()
)
```

## PoC ETL Run (Minimal)

Run:

```text
python -m examples.data_platform.multi_source_fusion_poc
```

Low-code runner:

```python
from di_effect_data.io_runtime import IOManager, run_pipeline_with_io

io_manager = IOManager()
io_manager.register_source('rdbms', rdbms_reader)
io_manager.register_source('file', csv_reader)
io_manager.register_sink('dolphindb', ddb_writer)
io_manager.register_sink('file', csv_writer)

run_pipeline_with_io(spec, io_manager)
```

## Execution Notes

- The PoC uses SQLite and CSV files as dependency-free stand-ins.
- `updated_at` chooses the latest record during merge (reconciliation step).
- Optional `faker` usage is guarded; static data is used when unavailable.
- PIT merge follows in the CDC/PIT section (05_PIT_CDC).

## Evidence Bundle

- Example file: `examples/data_platform/multi_source_fusion_poc.py`
- Smoke test: `tests/integration/test_examples_smoke.py::test_multi_source_fusion_example`

# Data Platform - DB and Object Store PoC

Part of the Data Platform guide. Index: [../README.md](../README.md)<br>
Section Index: [README.md](README.md)<br>
Back: [../../README.md](../../README.md)<br>
Spec/Plan/Runner: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)<br>

---

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Object Store to DB)](#poc-dsl-object-store-to-db)
- [PoC DSL (DB to Object Store)](#poc-dsl-db-to-object-store)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

## Purpose

> **Goal**: Prove DB and object store connectors are modeled via `source.*` and `sink.*` metadata.

This PoC runs a full ETL that reads from an object store-like source (`s3`/`oss` metadata),
loads to a database (`rdbms` metadata), then reads back and exports to object store.

## Capability Statement

- `source.type = s3` + `source.uri` describe object store inputs (S3/OSS compatible).
- `sink.type = rdbms` + `sink.table` + `sink.database` describe DB outputs.
- The same spec is runnable locally via `IOManager` and portable to adapters.
- Linear ETL can omit explicit `connect`; the builder auto-chains steps.

## PoC DSL (Object Store to DB)

File: `examples/data_platform/db_object_store_poc.py`

```python
from di_effect_data.pipeline import etl, extract_step, load_step, step

source = {
    'type': 's3',
    'uri': 's3://demo-bucket/orders_raw.csv',
    'path': '/tmp/orders_raw.csv',
    'format': 'csv',
}

sink = {
    'type': 'rdbms',
    'database': '/tmp/warehouse.db',
    'table': 'orders_curated',
    'mode': 'overwrite',
}

@step(inputs=('orders_raw',), outputs=('orders_curated',))
def transform_orders(rows):
    ...

spec = etl(
    'orders_object_store_to_db',
    extract_step(name='extract_orders', source=source, outputs=('orders_raw',)),
    transform_orders,
    load_step(name='load_db', inputs=('orders_curated',), sink=sink),
)
```

## PoC DSL (DB to Object Store)

```python
source = {
    'type': 'rdbms',
    'table': 'orders_curated',
    'path': '/tmp/warehouse.db',
}

sink = {
    'type': 's3',
    'uri': 's3://demo-bucket/orders_curated.json',
    'path': '/tmp/orders_curated.json',
    'format': 'json',
}

@step(name='prepare_export', inputs=('orders_curated',), outputs=('orders_export',))
def prepare_export(rows):
    ...

spec = etl(
    'orders_db_to_object_store',
    extract_step(name='extract_db', source=source, outputs=('orders_curated',)),
    prepare_export,
    load_step(name='load_object', inputs=('orders_export',), sink=sink),
)
```

## PoC ETL Run (Minimal)

Run:

```text
python -m examples.data_platform.db_object_store_poc
```

Low-code runner:

```python
from di_effect_data.io_runtime import IOManager, run_pipeline_with_io

io_manager = IOManager()
io_manager.register_source('s3', object_store_reader)
io_manager.register_sink('s3', object_store_writer)
io_manager.register_source('rdbms', db_reader)
io_manager.register_sink('rdbms', db_writer)
run_pipeline_with_io(spec, io_manager)
```

## Execution Notes

- The PoC runner maps `s3` metadata to local files via `source.path` and `sink.path` (same applies to OSS).
- `rdbms` is implemented with SQLite for a dependency-free demo; production adapters map to real DBs.
- For multi-sink, add multiple `load_step` nodes sharing the same upstream dataset; explicit edges are optional.

## Evidence Bundle

- Example file: `examples/data_platform/db_object_store_poc.py`
- Smoke test: `tests/integration/test_examples_smoke.py::test_db_object_store_example`
- DSL policy keys: `source.*`, `sink.*` in `docs/ssot/guides/data-platform/90_APPENDIX.md`

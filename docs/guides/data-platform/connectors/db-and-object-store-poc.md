# Data Platform - DB and Object Store PoC

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Connectors](../connectors.md)
- **Back**: [Connectors](../connectors.md)

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Object Store to DB)](#poc-dsl-object-store-to-db)
- [PoC DSL (DB to Object Store)](#poc-dsl-db-to-object-store)
- [PoC DSL (Object Store Ingestion)](#poc-dsl-object-store-ingestion)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

---

## Purpose

> **Goal**: Prove DB and object store connectors are modeled via `source.*` and `sink.*` metadata.

This PoC runs a full ETL that reads from an object store-like source (`s3`/`oss` metadata), loads to
a database (`rdbms` metadata), then reads back and exports to object store.

---

## Capability Statement

- `source.type = s3` + `source.uri` describe object store inputs (S3/OSS compatible).
- `sink.type = rdbms` + `sink.table` + `sink.database` describe DB outputs.
- The same spec is runnable locally via `IOManager` and portable to adapters.
- Linear ETL can omit explicit `connect`; the spec auto-chains steps in order.

---

## PoC DSL (Object Store to DB)

File: [`examples/data_ingestion/storage/hybrid.py`][ref-1]

```python
from di_effect_data.io.spec.database.rdbms.sink import rdbms_sink
from di_effect_data.io.spec.object_store import s3_source
from di_effect_data.pipeline.dsl.steps import extract_step, load_step, pipeline, step

source = s3_source(uri="s3://demo-bucket/orders_raw.csv", fmt="csv")
sink = rdbms_sink(
    table="orders_curated",
    database="var/data/examples/warehouse.db",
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

---

## PoC DSL (DB to Object Store)

```python
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.object_store import s3_sink

source = rdbms_source(table="orders_curated", database="var/data/examples/warehouse.db")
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

---

## PoC DSL (Object Store Ingestion)

File: [`examples/data_ingestion/storage/object_store.py`][ref-2]

```python
from di_effect_data.io.spec.object_store import oss_sink, s3_source
from di_effect_data.pipeline.dsl.steps import extract_step, load_step, pipeline, step
from di_effect_data.io.connectors.registration.storage.object_store import (
    register_object_store_io,
)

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

---

## PoC ETL Run (Minimal)

Run:

Canonical example runner: [RUN-21](../../reference/runbook-registry.md).

```bash
di-effect repo workflow data-platform examples
```

Low-code runner:

```python
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.connectors.registration.storage.object_store import (
    register_object_store_io,
)
from di_effect_data.io.connectors.registration.database.rdbms.register import (
    register_rdbms_io,
)

io_manager = IOManager()
register_object_store_io(io_manager)
register_rdbms_io(io_manager)
run_pipeline_with_io(spec, io_manager)
```

---

## Execution Notes

- The PoC uses a stubbed S3 client; `register_object_store_io` decodes CSV when `source.format=csv`.
- `parse_orders` still casts into numeric types for the transform step.
- `rdbms` is implemented with SQLite for a dependency-free demo; production adapters map to real
  DBs.
- For multi-sink, add multiple `load_step` nodes sharing the same upstream dataset; explicit edges
  are optional.

---

## Evidence Bundle

- Example file: [`examples/data_ingestion/storage/hybrid.py`][ref-3]
- Smoke test: `tests/integration/data_platform`
  `test_data_platform_examples.py::test_db_object_store_example` ([source][ref-4])
- DSL policy keys: `source.*`, `sink.*` in
  [Policy DSL - Metadata Keys](../appendix.md#policy-dsl---metadata-keys)

[ref-1]: ../../../../examples/data_ingestion/storage/hybrid.py
[ref-2]: ../../../../examples/data_ingestion/storage/object_store.py
[ref-3]: ../../../../examples/data_ingestion/storage/hybrid.py
[ref-4]: ../../../../tests/integration/data_platform/test_data_platform_examples.py

# Data Platform - RDBMS to DolphinDB PoC

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Connectors](../connectors.md)
- **Back**: [Connectors](../connectors.md)

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (RDBMS to DolphinDB + CSV)](#poc-dsl-rdbms-to-dolphindb--csv)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

______________________________________________________________________

## Purpose

> **Goal**: Show RDBMS extraction (MySQL-style) into DolphinDB with a CSV fan-out sink.

This PoC is batch-first and demonstrates a SQL-driven extract with `source.type = rdbms`, then
writes to DolphinDB (`sink.type = dolphindb`) and a CSV export sink.

______________________________________________________________________

## Capability Statement

- `source.type = rdbms` + `source.table` + `source.params` describe SQL sources.
- `resource.uri` + `SQL_DIALECT` define the script and dialect (`mysql` shown).
- `sink.type = dolphindb` + `sink.database` + `sink.table` describe DolphinDB outputs.
- Multi-sink fan-out is inferred via shared `inputs/outputs`; explicit edges stay optional.

______________________________________________________________________

## PoC DSL (RDBMS to DolphinDB + CSV)

File: [`examples/data_ingestion/rdbms_connector.py`](../../../../examples/data_ingestion/rdbms_connector.py)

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
    source=rdbms_source(table="orders", database="var/data/examples/orders.db"),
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
    sink=file_sink(path="var/data/examples/orders.csv", fmt="csv"),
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

______________________________________________________________________

## PoC ETL Run (Minimal)

Run:

Canonical example runner: [RUN-80](../../reference/runbook-registry.md) with module
`examples.data_ingestion.rdbms_connector`.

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

______________________________________________________________________

## Execution Notes

- The PoC uses SQLite as a dependency-free stand-in for RDBMS; production uses MySQL/Postgres/MSSQL.
- `SQL_DIALECT = "mysql"` shows the intended SQL dialect for the script path.
- The DolphinDB sink writes to `sink.path` in the demo (file-backed fallback); production wiring
  injects a real `DolphinDbClient`.
- CDC + PIT are Stage 1 items; this PoC is the Stage 0 batch closure anchor.

______________________________________________________________________

## Evidence Bundle

- Example file: [`examples/data_ingestion/rdbms_connector.py`](../../../../examples/data_ingestion/rdbms_connector.py)
- Smoke test:
  [`tests/integration/data_platform/test_data_platform_examples.py::test_rdbms_poc_example`](../../../../tests/integration/data_platform/test_data_platform_examples.py)
- Evidence artifacts: `plugin_inventory.json`, `connector_versions.json`

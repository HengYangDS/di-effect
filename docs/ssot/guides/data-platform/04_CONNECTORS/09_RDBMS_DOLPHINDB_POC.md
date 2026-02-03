# Data Platform - RDBMS to DolphinDB PoC

Part of the Data Platform guide. Index: [../README.md](../README.md)<br>
Section Index: [README.md](README.md)<br>
Back: [../../README.md](../../README.md)<br>
Spec/Plan/Runner: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)<br>

---

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (RDBMS to DolphinDB + CSV)](#poc-dsl-rdbms-to-dolphindb-csv)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

## Purpose

> **Goal**: Show RDBMS extraction (MySQL-style) into DolphinDB with a CSV fan-out sink.

This PoC is batch-first and demonstrates a SQL-driven extract with
`source.type = rdbms`, then writes to DolphinDB (`sink.type = dolphindb`)
and a CSV export sink.

## Capability Statement

- `source.type = rdbms` + `source.table` + `source.params` describe SQL sources.
- `sql.path` + `sql.dialect` define the script and dialect (`mysql` shown).
- `sink.type = dolphindb` + `sink.database` + `sink.table` describe DolphinDB outputs.
- Multi-sink fan-out uses `etl_fanout` to route curated data into multiple sinks.

## PoC DSL (RDBMS to DolphinDB + CSV)

File: `examples/data_platform/rdbms_poc.py`

```python
from di_effect_data.pipeline import etl_fanout, extract_step, load_step, step

@step(inputs=('orders_raw',), outputs=('orders_curated',))
def transform_orders(rows):
    ...

extract = extract_step(
    name='extract_rdbms',
    source={
        'type': 'rdbms',
        'table': 'orders',
        'params': {'database': '/tmp/orders.db'},
    },
    outputs=('orders_raw',),
    metadata={'sql.path': '/tmp/orders.sql', 'sql.dialect': 'mysql'},
)

load_ddb = load_step(
    name='load_ddb',
    inputs=('orders_curated',),
    sink={
        'type': 'dolphindb',
        'database': 'dfs://warehouse',
        'table': 'orders',
    },
)

load_csv = load_step(
    name='load_csv',
    inputs=('orders_curated',),
    sink={'type': 'file', 'path': '/tmp/orders.csv', 'format': 'csv'},
)

spec = etl_fanout(
    'orders_rdbms_to_ddb_csv',
    extract,
    transform_orders,
    load_ddb,
    load_csv,
    upstream='transform_orders',
    downstreams=('load_ddb', 'load_csv'),
)
```

## PoC ETL Run (Minimal)

Run:

```text
python -m examples.data_platform.rdbms_poc
```

Low-code runner:

```python
from di_effect_data.io_runtime import IOManager, io_pipeline

io_manager = IOManager()
io_manager.register_source('rdbms', rdbms_reader)
io_manager.register_sink('dolphindb', ddb_writer)
io_manager.register_sink('file', csv_writer)

io_pipeline(
    spec.name,
    io_manager,
    *spec.steps,
    fanout_upstream='transform_orders',
    fanout_downstreams=('load_ddb', 'load_csv'),
)
```

## Execution Notes

- The PoC uses SQLite as a dependency-free stand-in for RDBMS; production uses MySQL/Postgres/MSSQL.
- `sql.dialect = mysql` shows the intended SQL dialect for the script path.
- CDC + PIT are Stage 1 items; this PoC is the Stage 0 batch closure anchor.

## Evidence Bundle

- Example file: `examples/data_platform/rdbms_poc.py`
- Smoke test: `tests/integration/test_examples_smoke.py::test_rdbms_poc_example`

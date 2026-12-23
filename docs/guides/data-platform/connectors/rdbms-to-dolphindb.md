---
subject: di-effect:guides:data-platform:connectors:rdbms-to-dolphindb
role: how-to
state: canonical
relations:
  part_of: README.md
---

# Data Platform - RDBMS to DolphinDB

This example reads a table through the `rdbms` kind, transforms the rows, and writes them to two
sinks: a DolphinDB sink and a CSV file. It runs without any service: the source is a SQLite file and
the DolphinDB sink writes its payload to a JSON file.

The example is [`examples/data_platform/ingestion/connectors/rdbms.py`][example-rdbms]; its pipeline
is built in `examples/data_platform/ingestion/_rdbms_connector/pipeline.py`.

---

## What It Shows

- `source.type` = `rdbms` with `source.table` and a SQL resource in `resource.uri`. `sql.dialect` is
  `mysql`, the dialect the statement is written for; the example executes it on SQLite.
- `sink.type` = `dolphindb` with `sink.database`, `sink.table` and `sink.path`.
- Two load steps read the same dataset, so the fan-out needs no explicit edge.

```python
from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_core.markers.injection import Param
from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.file import file_sink
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step

Rows = list[dict[str, object]]


@step(inputs=("orders_raw",), outputs=("orders_curated",))
def transform_orders(rows: Param[Rows]) -> Rows:
    return [row for row in rows if row["amount"] > 0]


extract = extract_step(
    name="extract_rdbms",
    source=rdbms_source(table="orders", database="build/runtime/work/examples/data/orders.sqlite"),
    outputs=("orders_raw",),
    metadata={
        "resource.uri": "res://di-effect/examples/sql/common/examples/orders/orders-extract@v1",
        SQL_DIALECT: "mysql",
    },
)

load_ddb = load_step(
    name="load_ddb",
    inputs=("orders_curated",),
    sink=dolphindb_sink(
        database="dfs://warehouse",
        table="orders",
        path="build/runtime/work/examples/data/orders_ddb.json",
    ),
)

load_csv = load_step(
    name="load_csv",
    inputs=("orders_curated",),
    sink=file_sink(path="build/runtime/work/examples/data/orders.csv", fmt="csv"),
)

spec = pipeline("orders_rdbms_to_ddb_csv").steps(extract, transform_orders, load_ddb, load_csv).build()
assert ("transform_orders", "load_ddb") in spec.edges
assert ("transform_orders", "load_csv") in spec.edges
```

---

## Run

```bash
python -m examples.data_platform.ingestion.connectors.rdbms
```

The example registers three handlers and runs the spec through the IO runner:

```python
from di_effect_data.io.connectors.registration.database.dolphindb.register import (
    register_dolphindb_io,
)
from di_effect_data.io.connectors.registration.database.rdbms.register import register_rdbms_io
from di_effect_data.io.connectors.registration.filesystem.local import register_file_io
from di_effect_data.io.runtime.manager import IOManager

io_manager = IOManager()
register_rdbms_io(io_manager)
register_dolphindb_io(io_manager)
register_file_io(io_manager)
```

`test_rdbms_reference_example` in
[`tests/integration/data_platform/test_data_platform_examples.py`][test-examples] runs the example
and checks the two edges and the row counts of both sinks.

---

## Limits

- No row reaches a DolphinDB server. `register_dolphindb_io` without a client writes the payload
  file. With a client, the sink runs a script that receives the rows as `data`; see
  [SQL and DolphinDB](sql-and-dolphindb.md).
- With a URL in `source.uri` the `rdbms` kind uses SQLAlchemy and needs
  `di-effect-adapters[sqlalchemy]` and the driver of the database.
- [Quant Daily E2E](quant-daily-e2e.md) is the example that talks to MySQL and DolphinDB.

[example-rdbms]: ../../../../examples/data_platform/ingestion/connectors/rdbms.py
[test-examples]: ../../../../tests/integration/data_platform/test_data_platform_examples.py

# SQL Output Mapping - IO Managers

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

| Dataset           | Sink           | Format  | Example                          |
| ----------------- | -------------- | ------- | -------------------------------- |
| `orders_snapshot` | object storage | parquet | `s3://warehouse/orders_snapshot` |
| `orders_raw`      | local fs       | csv     | `/data/orders_raw.csv`           |

```python
from di_effect_data.io_spec.duckdb import duckdb_sink
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_PARAMS
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step

SRC = rdbms_source(table="orders")
SRC.update(
    {
        RESOURCE_URI: "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
        SQL_DIALECT: "postgres",
        SQL_PARAMS: {"ds": "2024-01-01"},
    }
)
SINK = duckdb_sink(
    table="orders",
    database="/data/warehouse.duckdb",
    mode="append",
)


@step
def transform(rows: object) -> object:
    return rows


etl = pipeline("orders_unified").steps(
    extract_step(name="extract_orders", source=SRC, outputs=("orders_stage",)),
    transform,
    load_step(name="load_orders", inputs=("orders_stage",), sink=SINK),
)
```

Notes:

- The dataset registry lives in config, not pipeline code.
- IO managers resolve dataset ids to locations and formats.

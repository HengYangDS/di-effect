# Connector Contract - Minimal

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

```python
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.pipeline.steps import dolphindb_step, pipeline, sql_step

sql_to_ddb = pipeline("orders_elt").steps(
    sql_step(
        name="extract_orders",
        resource_uri="res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
        dialect="postgres",
        outputs=("orders_stage",),
    ),
    dolphindb_step(
        name="load_orders",
        resource_uri="res://di-effect/examples/ddb/examples/orders/load_orders@v1",
        inputs=("orders_stage",),
        outputs=("dwd_orders_detail",),
        metadata={DDB_TARGET_TABLE: "orders_detail"},
    ),
)
```

Notes:

- Connectors resolve by `source.type` and `sink.type` providers.
- IO managers handle format conversion (csv/parquet/feather).
- Connectors live in extensions (for example `di-effect-db`, `di-effect-cloud`, `di-effect-api`).
- Use `sql_step` + `dolphindb_step` for RDBMS -> DolphinDB ELT.

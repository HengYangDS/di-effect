# Multi-source Fusion - Minimal DSL

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

> **Goal**: Combine primary/backup sources with deterministic merge and explicit degradation.

Key takeaways:

- Extract each source independently; keep lineage for every input.
- Primary step declares `source.candidates` and degrade policy.
- Merge uses a deterministic key + timestamp and idempotent sink.

Example (primary + backup + merge):

```python
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.io_spec.object_store import s3_source
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.pipeline.steps import extract_step, pipeline, sql_step

PRIMARY = rdbms_source(table="orders")
PRIMARY.update(
    {
        RESOURCE_URI: "res://di-effect/examples/sql/postgres/examples/orders/orders_primary@v1",
        SQL_DIALECT: "postgres",
        "source.candidates": ["s3://raw/orders_backup"],
        "source.failover.mode": "auto",
        "source.degrade.policy": "last_success",
        "source.degrade.max_staleness_s": 86400,
    }
)

BACKUP = s3_source(uri="s3://raw/orders_backup", fmt="parquet")

fusion = pipeline("orders_fusion").steps(
    extract_step(name="extract_primary", source=PRIMARY, outputs=("orders_a",)),
    extract_step(name="extract_backup", source=BACKUP, outputs=("orders_b",)),
    sql_step(
        name="merge_orders",
        resource_uri="res://di-effect/examples/sql/postgres/examples/orders/merge_orders@v1",
        dialect="postgres",
        inputs=("orders_a", "orders_b"),
        outputs=("orders_curated",),
        metadata={
            SQL_MODE: "execute",
            "sink.mode": "merge",
            "backfill.dedup_key": "order_id",
            "source.params": {
                "merge_key": "order_id",
                "merge_ts": "updated_at",
                "source_priority": ["orders_a", "orders_b"],
            },
        },
    ),
)
```

Notes:

- `merge_orders.sql` reads from datasets `orders_a` and `orders_b` via the dataset registry.
- Failover/degrade decisions are recorded in the audit sink.

Minimal merge SQL (portable pattern):

PostgreSQL:

```text
-- merge_orders.sql (postgres)
with unified as (
  select *, 'orders_a' as source_id from {{dataset('orders_a')}}
  union all
  select *, 'orders_b' as source_id from {{dataset('orders_b')}}
),
ranked as (
  select
    *,
    row_number() over (
      partition by order_id
      order by updated_at desc,
               case source_id when 'orders_a' then 1 else 2 end
    ) as rn
  from unified
)
select * from ranked where rn = 1;
```

DuckDB:

```text
-- merge_orders.sql (duckdb)
with unified as (
  select *, 'orders_a' as source_id from {{dataset('orders_a')}}
  union all
  select *, 'orders_b' as source_id from {{dataset('orders_b')}}
),
ranked as (
  select
    *,
    row_number() over (
      partition by order_id
      order by updated_at desc,
               case source_id when 'orders_a' then 1 else 2 end
    ) as rn
  from unified
)
select * from ranked where rn = 1;
```

MySQL 8+:

```text
-- merge_orders.sql (mysql 8+)
with unified as (
  select *, 'orders_a' as source_id from {{dataset('orders_a')}}
  union all
  select *, 'orders_b' as source_id from {{dataset('orders_b')}}
),
ranked as (
  select
    *,
    row_number() over (
      partition by order_id
      order by updated_at desc,
               case source_id when 'orders_a' then 1 else 2 end
    ) as rn
  from unified
)
select * from ranked where rn = 1;
```

SQL Server (MSSQL):

```text
-- merge_orders.sql (mssql)
with unified as (
  select *, 'orders_a' as source_id from {{dataset('orders_a')}}
  union all
  select *, 'orders_b' as source_id from {{dataset('orders_b')}}
),
ranked as (
  select
    *,
    row_number() over (
      partition by order_id
      order by updated_at desc,
               case source_id when 'orders_a' then 1 else 2 end
    ) as rn
  from unified
)
select * from ranked where rn = 1;
```

Notes:

- `{{dataset(...)}}` is adapter-templated to a physical table/view.
- Use `merge_key` and `merge_ts` names consistent with `source.params`.

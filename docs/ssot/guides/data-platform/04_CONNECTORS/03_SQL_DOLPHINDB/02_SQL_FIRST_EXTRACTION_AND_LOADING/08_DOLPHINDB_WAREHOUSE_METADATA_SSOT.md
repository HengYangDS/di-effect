# DolphinDB Warehouse Metadata (SSOT)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

> **Goal**: Express DolphinDB table intent (TSDB/OLAP/stream/text/vector/plugin) as metadata.

Key metadata:

- `ddb.table.type`: `olap` / `tsdb` / `memory` / `stream` / `textdb` / `vectordb` / `plugin`
- `ddb.table.partition`: partition spec (engine-specific)
- `ddb.table.options`: engine options (compression, sort cols, cache, etc.)
- `ddb.plugin.name`: plugin name when `ddb.table.type=plugin`

Example (TSDB target):

```python
from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_TARGET_TABLE

sink = dolphindb_sink(
    database="dfs://warehouse",
    table="a_share_daily",
    table_type="tsdb",
    table_partition={"type": "hash", "columns": ["symbol"], "buckets": 32},
    table_options={"compression": "lz4", "sort_cols": ["symbol", "trade_date"]},
)
```

Notes:

- These keys are passed to the DolphinDB scripts; table creation remains script-driven.
- Use `ddb.table.type` to select TSDB/OLAP/stream/TextDB/VectorDB behavior inside the script.
- `ddb.table.partition` and `ddb.table.options` are intentionally generic to keep SSOT stable.
- Runtime merges `ddb.*` table intent keys into `ddb.params` when invoking scripts; explicit
  `ddb.params` keys take precedence.

# SQL-First Extraction and Loading

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - SQL and DolphinDB](../03_SQL_DOLPHINDB.md)

> **Goal**: Let analysts own `.sql` while pipelines stay declarative and minimal.

Key takeaways:

- SQL lives in files; pipelines reference paths and datasets.
- Executors and credentials are injected via providers.
- Outputs are resolved by IO managers, not step code.

```python
from di_effect_data.pipeline.steps import pipeline, sql_step

etl = pipeline("orders_etl").steps(
    sql_step(
        name="extract_orders",
        resource_uri="res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
        dialect="postgres",
        outputs=("orders_raw",),
    )
)
```

Preferred helper usage (script paths + metadata keys):

```python
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.pipeline.steps import extract_step

step = extract_step(
    name="extract_orders",
    source={"source.type": "rdbms", "source.table": "orders"},
    outputs=("orders_raw",),
    metadata={
        RESOURCE_URI: "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
        SQL_DIALECT: "postgres",
    },
)
```

Minimal DSL:

```python
from typing import Mapping

from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_keys import SQL_PARAMS
from di_effect_db.sql import SqlExecutor
from di_effect_db.sql import build_sql_params
from di_effect_db.sql import resolve_sql_mode
from di_effect_db.sql import run_sql_step
from di_effect_stdlib.resources import resolve_resource_path


def run_step(
    executor: SqlExecutor, meta: Mapping[str, object], runtime_ctx: Mapping[str, object]
) -> object:
    params = build_sql_params(meta, runtime_ctx)
    mode = resolve_sql_mode(meta)
    sql_path = resolve_resource_path(str(meta[RESOURCE_URI]), resource_type="sql")
    return run_sql_step(executor, path=str(sql_path), params=params, mode=mode)
```

Notes:

- Analysts edit `.sql`; app code points to paths and datasets.
- Connections and credentials are injected via providers.
- `outputs` map to file sinks (csv/parquet/feather) or DB tables via IO managers.
- Use `SQL_PARAMS` for runtime values.
- Use `SQL_MODE="execute"` for DDL or merge operations.

## Section Index

This document is split into focused sections:

- [Resource Resolution Behavior
  (Summary)](02_SQL_FIRST_EXTRACTION_AND_LOADING/01_RESOURCE_RESOLUTION_BEHAVIOR_SUMMARY.md)
- [Separation of Concerns -
  SQL-First](02_SQL_FIRST_EXTRACTION_AND_LOADING/02_SEPARATION_OF_CONCERNS_SQL_FIRST.md)
- [Adapter Execution and Parameter
  Binding](02_SQL_FIRST_EXTRACTION_AND_LOADING/03_ADAPTER_EXECUTION_AND_PARAMETER_BINDING.md)
- [Provider Wiring - Framework](02_SQL_FIRST_EXTRACTION_AND_LOADING/04_PROVIDER_WIRING_FRAMEWORK.md)
- [SQL Output Mapping - IO
  Managers](02_SQL_FIRST_EXTRACTION_AND_LOADING/05_SQL_OUTPUT_MAPPING_IO_MANAGERS.md)
- [Extract and Load Skeleton -
  Code-as-Config](02_SQL_FIRST_EXTRACTION_AND_LOADING/06_EXTRACT_AND_LOAD_SKELETON_CODE_AS_CONFIG.md)
- [Connector Type Matrix](02_SQL_FIRST_EXTRACTION_AND_LOADING/07_CONNECTOR_TYPE_MATRIX.md)
- [DolphinDB Warehouse Metadata
  (SSOT)](02_SQL_FIRST_EXTRACTION_AND_LOADING/08_DOLPHINDB_WAREHOUSE_METADATA_SSOT.md)
- [DolphinDB Ecosystem Constraints
  (SSOT)](02_SQL_FIRST_EXTRACTION_AND_LOADING/09_DOLPHINDB_ECOSYSTEM_CONSTRAINTS_SSOT.md)
- [ETL Recipes - Minimal DSL](02_SQL_FIRST_EXTRACTION_AND_LOADING/10_ETL_RECIPES_MINIMAL_DSL.md)
- [API Reliability (HTTP
  Source)](02_SQL_FIRST_EXTRACTION_AND_LOADING/11_API_RELIABILITY_HTTP_SOURCE.md)
- [Connector Contract -
  Minimal](02_SQL_FIRST_EXTRACTION_AND_LOADING/12_CONNECTOR_CONTRACT_MINIMAL.md)
- [SQL-to-DolphinDB - ELT
  Pattern](02_SQL_FIRST_EXTRACTION_AND_LOADING/13_SQL_TO_DOLPHINDB_ELT_PATTERN.md)
- [Multi-source Fusion - Minimal
  DSL](02_SQL_FIRST_EXTRACTION_AND_LOADING/14_MULTI_SOURCE_FUSION_MINIMAL_DSL.md)
- [Multi-Source Merge and Conflict
  Policy](02_SQL_FIRST_EXTRACTION_AND_LOADING/15_MULTI_SOURCE_MERGE_AND_CONFLICT_POLICY.md)

For cross-links and navigation, use the section index above.

# Data Platform - Connectors and IO - SQL and DolphinDB

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Connectors](../connectors.md)
- **Back**: [Connectors](../connectors.md)

## Contents

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - SQL and DolphinDB](#data-platform---connectors-and-io---sql-and-dolphindb)
- [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)
- [DolphinDB In-Database Transform](#dolphindb-in-database-transform)

______________________________________________________________________

## Resource Resolution Behavior (Summary)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)
- Preferred: `res://` URIs resolved via the registry or pack layout.
- Accepted: `file://` and absolute paths for local development only (requires strict=false).
- Pack-relative paths are no longer supported; use `res://` URIs for reproducible runs.

______________________________________________________________________

## Separation of Concerns - SQL-First

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

| Concern          | Owner    | Artifact     | Notes                      |
| ---------------- | -------- | ------------ | -------------------------- |
| Query logic      | Analyst  | `.sql` files | Versioned with code        |
| Credentials      | Platform | DI providers | Secrets externalized       |
| Execution policy | Adapter  | SqlExecutor  | Retries, timeouts, metrics |
| Sink mapping     | Platform | IO manager   | File or DB sinks           |

______________________________________________________________________

## Adapter Execution and Parameter Binding

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

```python
from di_effect_compat.attrs import frozen
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_db.sql import SqlExecutor
from di_effect_db.sqlalchemy.executor import SqlAlchemyExecutor
from di_effect_db.sqlalchemy.engine import create_sqlalchemy_engine


@frozen(slots=True)
class DbConfig:
    dsn: str


@di.pure
def sql_executor(configuration: Inject[DbConfig]) -> SqlExecutor:
    engine = create_sqlalchemy_engine(configuration.dsn)
    return SqlAlchemyExecutor(engine)
```

Pooling (optional):

```python
from di_effect_db.sqlalchemy.engine import create_sqlalchemy_engine
from di_effect_db.sqlalchemy.engine import create_sqlalchemy_session_factory
from di_effect_db.sqlalchemy.config import SqlAlchemyEngineConfig
from di_effect_db.sqlalchemy.config import SqlAlchemySessionConfig
from di_effect_db.sqlalchemy.providers import sqlalchemy_session_factory
from di_effect_db.postgres import create_postgres_pool
from di_effect_db.sessions.scope import connection_scope

engine = create_sqlalchemy_engine("postgresql://admin:__SET_ME__@localhost/db")
session_factory = create_sqlalchemy_session_factory(
    engine, autoflush=False, expire_on_commit=False
)

pool = create_postgres_pool(
    "postgres://admin:__SET_ME__@localhost/db", min_size=1, max_size=10
)

with connection_scope(pool) as conn:
    # run SQL with conn
    pass

## DI provider wiring (optional)
session_factory = sqlalchemy_session_factory(
    SqlAlchemyEngineConfig(url="postgresql://admin:__SET_ME__@localhost/db"),
    SqlAlchemySessionConfig(session_kwargs={"autoflush": False}),
)
```

Notes:

- SQLAlchemy stays optional; use it when you need ORM or dialect features.
- For MySQL/MSSQL, use `create_mysql_pool` or `create_mssql_pool` for a simple pool, or rely on
  driver-level pooling.
- Pools are provider-owned; steps receive a client/session via DI.

______________________________________________________________________

## Provider Wiring - Framework

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

```python
DATASETS = {
    "orders_snapshot": {"uri": "s3://warehouse/orders_snapshot", "format": "parquet"},
    "orders_raw": {"uri": "var/data/examples/orders_raw.csv", "format": "csv"},
}
```

Notes:

- `SqlAlchemyExecutor` implements the `SqlExecutor` protocol for SQLAlchemy engines.
- Swap the executor for MySQL or MSSQL without changing app code.
- Credentials stay in config loaders or secret managers.
- Parameter binding stays outside core for flexibility.

______________________________________________________________________

## SQL Output Mapping - IO Managers

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

| Dataset           | Sink           | Format  | Example                            |
| ----------------- | -------------- | ------- | ---------------------------------- |
| `orders_snapshot` | object storage | parquet | `s3://warehouse/orders_snapshot`   |
| `orders_raw`      | local fs       | csv     | `var/data/examples/orders_raw.csv` |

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
    database="var/data/examples/warehouse.duckdb",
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

______________________________________________________________________

## Extract and Load Skeleton - Code-as-Config

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

```python
from typing import Mapping

from typing_extensions import Protocol


class SourceConnector(Protocol):
    def extract(self, meta: Mapping[str, object]) -> object:
        raise NotImplementedError("SourceConnector.extract must be implemented")


class SinkConnector(Protocol):
    def load(self, data: object, meta: Mapping[str, object]) -> object:
        raise NotImplementedError("SinkConnector.load must be implemented")
```

Notes:

- `extract_step` and `load_step` are DSL sugar around `source.*` and `sink.*`.
- Replace `source.type` with `file`, `ftp`, `s3`, or `api` as needed.
- Outputs remain datasets; IO managers handle file formats.
- For SQL-only, remove `transform`.
- For in-db ELT, replace `transform` + `load_step` with `dolphindb_step`.

______________________________________________________________________

## Connector Type Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

| Type        | Role   | Required Keys                      | Optional Keys                | Notes               |
| ----------- | ------ | ---------------------------------- | ---------------------------- | ------------------- |
| `rdbms`     | source | `RESOURCE_URI` or `source.table`   | `SQL_PARAMS`                 | Uses `SQL_DIALECT`  |
| `duckdb`    | source | `RESOURCE_URI` or `source.table`   | `source.params`              | DuckDB local DB     |
| `file`      | source | `source.path`                      | `source.format`              | csv/parquet/feather |
| `ftp`       | source | `source.uri`                       | `source.format`              | ftp(s)              |
| `s3`        | source | `source.uri`                       | `source.format`              | s3, s3a, or oss     |
| `api`       | source | `source.url`                       | `source.params`              | GET or POST         |
| `dolphindb` | source | `RESOURCE_URI`, `DDB_TARGET_TABLE` | `DDB_DATABASE`, `DDB_PARAMS` | script-driven       |
| `file`      | sink   | `sink.path`, `sink.format`         | -                            | csv/parquet/feather |
| `s3`        | sink   | `sink.uri`, `sink.format`          | -                            | object storage      |
| `duckdb`    | sink   | `sink.table`                       | `sink.database`, `sink.mode` | append/overwrite    |
| `dolphindb` | sink   | `sink.table`                       | `sink.database`, `sink.mode` | table load          |

Notes:

- Use `sink.mode` for append, overwrite, or merge behavior.
- For RDBMS, prefer `RESOURCE_URI` (res://) to keep SQL in files.
- For any source type, `source.candidates` and `source.degrade.*` enable failover and bounded
  degradation.
- When `RESOURCE_URI` points to a DolphinDB script, `DDB_TARGET_TABLE` is required (source or sink).

______________________________________________________________________

## DolphinDB Warehouse Metadata (SSOT)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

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

______________________________________________________________________

## DolphinDB Ecosystem Constraints (SSOT)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

> **Goal**: Keep connectors and plugins aligned with server baselines.

Key constraints:

- Plugin version branches must match the DolphinDB server version; load only aligned plugins.
- Prefer the Grafana backend data source; the front-end plugin is not maintained.
- Evidence bundles for DolphinDB pipelines should include plugin inventory and connector versions.

Notes:

- Connector and plugin baselines are tracked in research and promoted when validated.
- Record plugin inventory and connector versions in PoC and E2E evidence packs.

______________________________________________________________________

## ETL Recipes - Minimal DSL

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

| Recipe                | Source                           | Sink                      | Required Keys                                                  |
| --------------------- | -------------------------------- | ------------------------- | -------------------------------------------------------------- |
| RDBMS -> File         | `source.type=rdbms`              | `sink.type=file`          | `RESOURCE_URI`, `SQL_DIALECT`, `sink.path`, `sink.format`      |
| RDBMS -> DuckDB       | `source.type=rdbms`              | `sink.type=duckdb`        | `RESOURCE_URI`, `SQL_DIALECT`, `sink.table`                    |
| File/FTP/S3 -> DuckDB | `source.type` in {file, ftp, s3} | `sink.type=duckdb`        | `source.path` or `source.uri`, `source.format`, `sink.table`   |
| API -> S3/File        | `source.type=api`                | `sink.type` in {s3, file} | `source.url`, `sink.uri` or `sink.path`, `sink.format`         |
| S3/File -> DolphinDB  | `source.type` in {s3, file}      | `sink.type=dolphindb`     | `source.uri` or `source.path`, `source.format`, `sink.table`   |
| DolphinDB -> File     | `source.type=dolphindb`          | `sink.type=file`          | `RESOURCE_URI`, `DDB_TARGET_TABLE`, `sink.path`, `sink.format` |

Notes:

- Formats include csv/parquet/feather.
- `source.params` applies to API queries.
- `sink.database` and `sink.mode` are optional for DuckDB/DolphinDB.
- IO managers can map JSON to parquet.

______________________________________________________________________

## API Reliability (HTTP Source)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

> **Goal**: Provide deterministic, bounded retries for API ingestion.

Supported retry keys:

- `source.retry.attempts` (int, default: 1)
- `source.retry.wait_s` (float, base wait seconds)
- `source.retry.backoff` (float, multiplier)
- `source.retry.max_wait_s` (float, cap for exponential backoff)
- `source.retry.jitter_s` (float, random jitter)
- `source.retry.on_status` (str, comma-separated HTTP status codes; default: `429,500,502,503,504`)

Example:

```python
extract_step(
    name="extract_api",
    source={
        "source.type": "api",
        "source.url": "https://api.example.com/orders",
        "source.params": {"timeout_s": 10},
    },
    metadata={
        "source.retry.attempts": 3,
        "source.retry.wait_s": 1.0,
        "source.retry.backoff": 2.0,
        "source.retry.max_wait_s": 8.0,
        "source.retry.on_status": "429,500,502,503,504",
    },
    outputs=("orders_raw",),
)
```

______________________________________________________________________

## Connector Contract - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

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

______________________________________________________________________

## SQL-to-DolphinDB - ELT Pattern

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

```python
from typing import Mapping

from typing_extensions import Protocol


class DolphinDbClient(Protocol):
    def run_script(self, path: str, params: Mapping[str, object]) -> object:
        raise NotImplementedError("DolphinDbClient.run_script must be implemented")
```

Notes:

- `orders_stage` must be in a staging location readable by DolphinDB.
- Use `SQL_MODE="execute"` for DDL or merge operations when needed.

______________________________________________________________________

## Multi-source Fusion - Minimal DSL

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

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

______________________________________________________________________

## Multi-Source Merge and Conflict Policy

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SQL-First Extraction and Loading](#sql-first-extraction-and-loading)

> **Goal**: Merge multiple sources deterministically with minimal app logic.

Reader guide: Use this for multi-source consolidation or late-arriving corrections.

| Policy          | Rule                  | Encoding                        | Notes                   |
| --------------- | --------------------- | ------------------------------- | ----------------------- |
| Source priority | prefer listed sources | `source.params.source_priority` | stable tie-breaker      |
| Latest update   | max timestamp         | `source.params.merge_ts`        | requires timestamp      |
| Dedup           | unique key            | `backfill.dedup_key`            | idempotent              |
| Quarantine      | isolate conflicts     | `quality.severity=fail`         | send to quarantine sink |

Minimal spec (merge by key + timestamp):

```yaml
steps:
  - name: merge_orders
    inputs: [ds://raw/orders_a, ds://raw/orders_b]
    outputs: [ds://curated/orders]
    metadata:
      sink.mode: merge
      backfill.dedup_key: order_id
      source.params:
        merge_key: order_id
        merge_ts: updated_at
        source_priority: [orders_a, orders_b]
```

Notes:

- Use dataset ids to keep lineage explicit.
- Conflicts should be logged and optionally quarantined.

Example (conflict resolution):

```text
orders_a: order_id=42, updated_at=2026-01-01T10:00:00Z, status=paid
orders_b: order_id=42, updated_at=2026-01-01T10:05:00Z, status=refunded
policy: merge_ts=updated_at, source_priority=[orders_a, orders_b]
result: status=refunded (latest timestamp wins)
```

Minimal merge SQL (windowed):

```sql
SELECT *
FROM (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY order_id
      ORDER BY updated_at DESC, source_priority ASC
    ) AS rn
  FROM orders_union
) t
WHERE rn = 1;
```

DSL example (multi-source merge):

```python
from di_effect_data.pipeline.steps import pipeline, sql_step

merge_orders = pipeline("orders_merge").steps(
    sql_step(
        name="merge_orders",
        resource_uri="res://di-effect/examples/sql/postgres/examples/orders/merge_orders@v1",
        dialect="postgres",
        inputs=("ds://raw/orders_a", "ds://raw/orders_b"),
        outputs=("ds://curated/orders",),
        mode="execute",
        metadata={
            "sink.mode": "merge",
            "backfill.dedup_key": "order_id",
            "source.params": {
                "merge_key": "order_id",
                "merge_ts": "updated_at",
                "source_priority": ["orders_a", "orders_b"],
            },
        },
    )
)
```

Conflict handling policy:

| Conflict type      | Action        | Signal            | Notes         |
| ------------------ | ------------- | ----------------- | ------------- |
| Same key, later ts | accept latest | `merge_ts`        | default       |
| Same key, equal ts | use priority  | `source_priority` | deterministic |
| Missing key        | drop          | `quality.failed`  | log           |
| Schema mismatch    | quarantine    | `quality.failed`  | block publish |

Merge observability (minimal):

| Metric        | Signal               | Target  | Alert        |
| ------------- | -------------------- | ------- | ------------ |
| Conflict rate | `merge.conflict_pct` | < 1%    | P2 if > 5%   |
| Coverage      | `merge.coverage_pct` | >= 0.99 | P1 if < 0.95 |
| Late updates  | `merge.late_count`   | 0       | P2 if > 0    |

______________________________________________________________________

## SQL-First Extraction and Loading

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - SQL and DolphinDB](#data-platform---connectors-and-io---sql-and-dolphindb)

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
from di_effect_stdlib.resources.resolver import resolve_resource_path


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

______________________________________________________________________

## Section Index

This document is split into focused sections:

- [Resource Resolution Behavior
  (Summary)](#resource-resolution-behavior-summary)
- [Separation of Concerns -
  SQL-First](#separation-of-concerns---sql-first)
- [Adapter Execution and Parameter
  Binding](#adapter-execution-and-parameter-binding)
- [Provider Wiring - Framework](#provider-wiring---framework)
- [SQL Output Mapping - IO
  Managers](#sql-output-mapping---io-managers)
- [Extract and Load Skeleton -
  Code-as-Config](#extract-and-load-skeleton---code-as-config)
- [Connector Type Matrix](#connector-type-matrix)
- [DolphinDB Warehouse Metadata
  (SSOT)](#dolphindb-warehouse-metadata-ssot)
- [DolphinDB Ecosystem Constraints
  (SSOT)](#dolphindb-ecosystem-constraints-ssot)
- [ETL Recipes - Minimal DSL](#etl-recipes---minimal-dsl)
- [API Reliability (HTTP
  Source)](#api-reliability-http-source)
- [Connector Contract -
  Minimal](#connector-contract---minimal)
- [SQL-to-DolphinDB - ELT
  Pattern](#sql-to-dolphindb---elt-pattern)
- [Multi-source Fusion - Minimal
  DSL](#multi-source-fusion---minimal-dsl)
- [Multi-Source Merge and Conflict
  Policy](#multi-source-merge-and-conflict-policy)

For cross-links and navigation, use the section index above.

______________________________________________________________________

## DolphinDB In-Database Transform

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - SQL and DolphinDB](#data-platform---connectors-and-io---sql-and-dolphindb)

> **Goal**: Keep computation inside DolphinDB without dataframe extraction.

Key takeaways:

- Scripts execute in DolphinDB; steps return metadata or counts.
- Lineage still uses `inputs/outputs` even without data egress.
- Connection and pooling are owned by platform providers.

```python
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.pipeline.steps import dolphindb_step, pipeline

ddb = pipeline("orders_dwd").steps(
    dolphindb_step(
        name="derive_orders",
        resource_uri="res://di-effect/examples/ddb/examples/orders/derive_orders@v1",
        params={"src_db": "dfs://ods", "src_table": "orders"},
        metadata={
            DDB_DATABASE: "dfs://dwd",
            DDB_TARGET_TABLE: "orders_detail",
        },
        inputs=("ods_orders",),
        outputs=("dwd_orders_detail",),
    )
)
```

DolphinDB script (`res://di-effect/examples/ddb/examples/orders/derive_orders@v1`):

```text
src = loadTable("dfs://ods", "orders")
dst = select * from src where amount > 0
target = loadTable("dfs://dwd", "orders_detail")
tableInsert(target, dst)
```

Minimal DSL:

```python
from typing import Mapping
from di_effect_compat.attrs import frozen
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject


class DolphinDbClient:
    def run_script(self, resource_uri: str, params: Mapping[str, object]) -> object:
        return None


class DolphinDbSession(DolphinDbClient):
    def __init__(self, url: str, user: str, password: str) -> None:
        self.url = url
        self.user = user
        self.password = password


def run_ddb_step(
    client: DolphinDbClient,
    resource_uri: str,
    params: Mapping[str, object],
) -> object:
    return client.run_script(resource_uri, params)


@frozen(slots=True)
class DdbConfig:
    url: str
    user: str
    password: str


@di.pure
def dolphindb_client(configuration: Inject[DdbConfig]) -> DolphinDbClient:
    return DolphinDbSession(
        configuration.url, configuration.user, configuration.password
    )
```

Notes:

- Results stay inside DolphinDB; steps return metadata or row counts.
- `DDB_*` metadata declares database and target table policies.
- Scripts are versioned for rollback and audit.
- Prefer `tableInsert` for DFS tables to capture inserted row counts.
- Use `inputs/outputs` for lineage even when data stays in DB.
- `DDB_TARGET_TABLE` should match the table written.

Pooling (optional):

```python
from di_effect_db.dolphindb.pool import DolphinDbSessionPool
from di_effect_db.dolphindb.pool import DolphinDbPooledClient


@frozen(slots=True)
class DdbPoolConfig:
    url: str
    user: str
    password: str
    pool_size: int = 5
    keepalive_s: float = 0.0


@di.pure
def dolphindb_pool(configuration: Inject[DdbPoolConfig]) -> DolphinDbSessionPool:
    return DolphinDbSessionPool(
        configuration.url,
        configuration.user,
        configuration.password,
        max_size=configuration.pool_size,
        keepalive_s=configuration.keepalive_s,
    )


@di.pure
def dolphindb_pooled_client(pool: Inject[DolphinDbSessionPool]) -> DolphinDbClient:
    return DolphinDbPooledClient(pool)
```

______________________________________________________________________

## Separation of Concerns - DolphinDB

| Concern                | Owner               | Artifact        | Notes                      |
| ---------------------- | ------------------- | --------------- | -------------------------- |
| Transformation logic   | Analyst or engineer | `.dos` scripts  | Versioned with code        |
| Connection and session | Platform            | DI providers    | Pooling and auth           |
| Execution policy       | Adapter             | DolphinDbClient | Retries, timeouts, metrics |
| Lineage metadata       | Platform            | inputs/outputs  | Catalog and lineage        |

### Adapter and Provider Wiring - DolphinDB

```python
from di_effect_data.pipeline.steps import pipeline, dolphindb_step

layered = pipeline("orders_layers").steps(
    dolphindb_step(
        name="ods_to_dwd",
        resource_uri="res://di-effect/examples/ddb/examples/orders/ods_to_dwd@v1",
        inputs=("ods_orders",),
        outputs=("dwd_orders_detail",),
        metadata={DDB_TARGET_TABLE: "orders_detail"},
    ),
    dolphindb_step(
        name="dwd_to_dm",
        resource_uri="res://di-effect/examples/ddb/examples/orders/dwd_to_dm@v1",
        inputs=("dwd_orders_detail",),
        outputs=("dm_orders_summary",),
        metadata={DDB_TARGET_TABLE: "orders_summary"},
    ),
)
```

Notes:

- `DolphinDbSession` comes from `di-effect-db` (dolphindb adapter module).
- Load secrets via config or env, never inline in code.

### DolphinDB Layered Transform - ODS to DWD to DM

```python
pipeline_meta = {
    "release.version": "2.1.0",
}

script_registry = {
    "extract": {
        "path": "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
        "hash": "sha256:0123456789abcdef",
    },
    "transform": {
        "path": "res://di-effect/examples/sql/postgres/examples/orders/transform_orders@v1",
        "hash": "sha256:abcdef0123456789",
    },
    "load": {
        "path": "res://di-effect/examples/sql/postgres/examples/orders/load_orders@v1",
        "hash": "sha256:fedcba9876543210",
    },
}
```

Notes:

- Each step is a script artifact, so pipeline code stays minimal.
- Script hashes live in the script registry and are audited via `script.hash`.
- `inputs/outputs` document lineage across layers.

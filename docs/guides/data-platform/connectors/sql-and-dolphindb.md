---
subject: di-effect:guides:data-platform:connectors:sql-and-dolphindb
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Connectors and IO - SQL and DolphinDB

SQL statements and DolphinDB scripts are kept in files and named by a resource identifier. This page
describes how a resource is resolved, how SQL is executed, and what the DolphinDB adapter does
today. [Connectors and IO](../connectors.md) lists every connector kind and the connection
factories.

---

## Resources

A `.sql` or `.dos` file is named by a `res://` identifier such as
`res://di-effect/examples/sql/postgres/examples/orders/orders-extract@v1`. The resolver in
`di_effect_stdlib.resources.resolver` turns the identifier into a path.

- It reads the resource registry and the packs root. Without configuration it takes the nearest
  `resources/packs` directory above the working directory.
- `DI_EFFECT_PACKS_ROOT` and `DI_EFFECT_RESOURCE_REGISTRY` name the two locations when the working
  directory is elsewhere.
- By default resolution is strict: an identifier that the registry does not hold raises
  `FileNotFoundError`. `DI_EFFECT_RESOURCE_STRICT=0` allows the path to be derived from the
  identifier instead.
- The content hash of a registered resource is verified unless `DI_EFFECT_RESOURCE_NO_VERIFY` is
  set.
- A `file://` address and an absolute path are accepted as they are.

`di-effect resources resolve <identifier>` prints what an identifier resolves to; `--packs-root` and
`--registry` name the locations on the command line.

---

## SQL Execution

An executor implements the `SqlExecutor` protocol (`execute_path`, `fetch_path`) in
`di_effect_adapters.database.sql.execution.protocols`.

| Executor             | Module                                                | Extra                            |
| -------------------- | ----------------------------------------------------- | -------------------------------- |
| `SqlAlchemyExecutor` | `di_effect_adapters.database.sqlalchemy.execution`    | `di-effect-adapters[sqlalchemy]` |
| `AdbcExecutor`       | `di_effect_adapters.database.execution.adbc.executor` | `di-effect-adapters[adbc]`       |

`run_sql_step(executor, path=..., params=..., mode=...)` in
`di_effect_adapters.database.sql.execution.dispatch` resolves a `res://` or `file://` path, checks
the mode through `resolve_sql_mode` and calls `fetch_path` for the mode `extract` or `execute_path`
for the mode `execute`. Three metadata keys carry the rest:

| Key           | Meaning                                                                                                           |
| ------------- | ----------------------------------------------------------------------------------------------------------------- |
| `sql.dialect` | the dialect of the statement; the query IR records it, and a step that sets it needs `resource.uri`               |
| `sql.mode`    | `extract`, the default, fetches rows; `execute` runs the statement; any other value, `fetch` included, is refused |
| `sql.params`  | named parameters; `ds` is added from the schedule time when the mapping does not hold it                          |

The policy registry allows the same two values of `sql.mode`, so a value that passes validation also
runs.

```python
from collections.abc import Mapping

from di_effect_adapters.database.sql.execution.dispatch import run_sql_step
from di_effect_adapters.database.sql.execution.modes import resolve_sql_mode
from di_effect_adapters.database.sql.execution.parameters import build_sql_params
from di_effect_adapters.database.sql.execution.protocols import SqlExecutor
from di_effect_data.metadata.keys.resource import RESOURCE_URI


def run_step(
    executor: SqlExecutor, meta: Mapping[str, object], runtime_ctx: Mapping[str, object]
) -> object:
    params = build_sql_params(meta, runtime_ctx)
    mode = resolve_sql_mode(meta)
    return run_sql_step(executor, path=str(meta[RESOURCE_URI]), params=params, mode=mode)
```

The dependency-injection providers `sqlalchemy_engine`, `sqlalchemy_executor` and
`sqlalchemy_sessionmaker` in `di_effect_adapters.database.sqlalchemy.injection` build these objects
from a `SqlAlchemyEngineConfig`.

### The `rdbms` source and sink

An `extract_step` whose source has `source.type` = `rdbms` is the way a pipeline runs SQL through
the IO runner:

- With `source.uri` (or `url` in `source.params`) the source creates a SQLAlchemy engine for that
  URL. Without one it opens the SQLite file named by `database` in `source.params`.
- With `resource.uri` it runs that SQL file with the parameters of `sql.params`. Without one it
  selects every column of `source.table`.
- The sink requires `sink.table`. It inserts row by row; with `sink.mode` = `overwrite` it deletes
  the table's rows first.

```python
from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_adapters.database.sql.keys import SQL_PARAMS
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.pipeline.dsl.steps import extract_step

extract_orders = extract_step(
    name="extract_orders",
    source=rdbms_source(table="orders", database="build/runtime/work/examples/data/orders.sqlite"),
    outputs=("orders_raw",),
    metadata={
        RESOURCE_URI: "res://di-effect/examples/sql/common/examples/orders/orders-extract@v1",
        SQL_DIALECT: "postgres",
        SQL_PARAMS: {"start_date": "2024-01-01", "end_date": "2024-02-01"},
    },
)
```

A step can also run its SQL itself: its own callable calls `run_sql_step` with an executor.
[DSL Core](../dsl.md#step-helpers) shows such a step. The SQL keys on a step are read by validation
and by the query IR, and they are carried into the orchestrator projections.

---

## DolphinDB

Install the client with `di-effect-adapters[dolphindb]`. The integration stack starts a DolphinDB
server with the Compose profile `heavy`; `uv run nox -s services -- tests/services/heavy` runs the
two tests that talk to it.

### Session

`create_dolphindb_session(address, user=..., password=...)` in
`di_effect_adapters.database.dolphindb.sessions.factory` creates the client's session and connects
it. It accepts an address, a `DdbEndpoint` or a `DdbConnectionConfig`; the config carries
`DdbSessionOptions` and `DdbConnectOptions` (startup script, high availability, reconnect,
timeouts).

```python
import os

from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session

session = create_dolphindb_session(
    f"127.0.0.1:{os.environ['DI_EFFECT_IT_DOLPHINDB_PORT']}",
    user=os.environ["DI_EFFECT_IT_DOLPHINDB_USER"],
    password=os.environ["DI_EFFECT_IT_DOLPHINDB_PASSWORD"],
)
try:
    session.run("share table(1:0, `id`note, [INT, STRING]) as round_trip")
    session.run("insert into round_trip values (7, `written)")
    rows = session.run("select id, note from round_trip").to_dict("records")
    session.run("undef(`round_trip, SHARED)")
finally:
    session.close()
```

This is the round trip of `tests/services/heavy/test_dolphindb.py`: the session's own `run` with
script text. It needs the stack with the profile `heavy` and its variables in the environment.

### Script runner

`run_dolphindb_script(session, script_path, params=None, *, data=None)` in
`di_effect_adapters.database.dolphindb.script` resolves a `.dos` resource, reads it and runs its
text with the session's `run`; `run_dolphindb_inline` does the same for script text.
`DolphinDbSession` and `DolphinDbSessionReuseClient` wrap the runner as `run_script`; the providers
`dolphindb_client`, `dolphindb_session_reuse_pool` and `dolphindb_session_reuse_client` in
`di_effect_adapters.database.dolphindb.providers` build them from configuration. The reuse pool
keeps up to `max_size` sessions (default 5).

A script receives its inputs as two session variables, defined for the run and removed after it,
whether the script succeeds or fails:

- `params`: a parameter mapping that is not empty, uploaded as one dictionary. Read a value at the
  script's top level, as `params["ddb.target.table"]`; a nested mapping reads as
  `params["ddb.table.partition"]["buckets"]`. An empty mapping is not uploaded, so a script that
  reads `params` without one fails by name.
- `data`: the sink's rows. A list of row mappings becomes a pandas DataFrame, which the client
  uploads as an in-memory table; any other value is uploaded as it is. An empty list is refused,
  because a table without rows has no columns.

A function that the script defines does not see a session variable: pass `params` or `data` to it as
an argument. A script that assigns `params` or `data` overwrites its input. When a script fails and
the removal of its inputs fails too, the script's error is raised, with the removal's failure as a
note.

The runner returns what the session returns. A script that ends in an assignment, a definition or a
void call returns `None`, and that is a successful run. The `protocol` option takes the client's
constants `PROTOCOL_DEFAULT`, `PROTOCOL_DDB`, `PROTOCOL_PICKLE` and `PROTOCOL_ARROW`, which
`di_effect_adapters.database.dolphindb.config.connection.session` exports; compression needs
`PROTOCOL_DEFAULT` or `PROTOCOL_DDB`. The Arrow protocol is not supported: the
[DolphinDB study](../../../research/dolphindb-ecosystem.md) found that its upload failed against the
server.

### Source and sink

`register_dolphindb_io(io_manager, client=...)` registers the `dolphindb` kind.

- Sink without a client: the sink needs `sink.path` and writes a JSON file with the database, the
  table, the mode and the rows. Nothing is sent to a server. The example pipelines and their tests
  use this form.
- Sink with a client: the sink needs `resource.uri` and calls `run_script` with it, its parameters
  and its rows as `data`. With no rows it runs no script and writes zero rows.
- Source: needs a client and a `res://` identifier, and calls `run_script`. A script that returns
  `None` is refused, because a source without rows is not a read.

The keys `ddb.database`, `ddb.target.table`, `ddb.table.type`, `ddb.table.partition`,
`ddb.table.options` and `ddb.plugin.name` reach the script in `params` when a step carries them.
Validation requires `ddb.target.table` on every step whose `resource.uri` names a DolphinDB script,
and `dolphindb_source` always sets it. Two scripts of the examples pack serve these paths:
[`read-table.dos`](../../../../resources/packs/examples/ddb/examples/io/read-table.dos) selects the
table that `params["ddb.target.table"]` names, and
[`append-rows.dos`](../../../../resources/packs/examples/ddb/examples/io/append-rows.dos) appends
`data` to it. The service tests in `tests/services/heavy/test_dolphindb.py` run both against the
server.

`dolphindb_sink` records the table intent as metadata:

```python
from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink

sink = dolphindb_sink(
    database="dfs://warehouse",
    table="a_share_daily",
    path="build/runtime/work/examples/data/a_share_daily.json",
    table_type="tsdb",
    table_partition={"type": "hash", "columns": ["symbol"], "buckets": 32},
    table_options={"compression": "lz4", "sort_cols": ["symbol", "trade_date"]},
)
assert sink["ddb.table.type"] == "tsdb"
```

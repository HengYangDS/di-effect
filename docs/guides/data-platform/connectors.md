---
subject: di-effect:guides:data-platform:connectors
role: reference
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Connectors and IO

A source or a sink is a mapping of metadata keys under `source.*` or `sink.*`. An `IOManager` holds
one handler per kind and dispatches on `source.type` or `sink.type`. The kinds and the keys each
kind requires are defined in `di_effect_data.io.connectors.semantics`.

The pages under [`connectors/`](connectors/README.md) go into SQL and DolphinDB and into two worked
examples.

---

## Kinds

| Kind        | Source requires                             | Sink requires              | Registration function        | Extra, when one is needed                            |
| ----------- | ------------------------------------------- | -------------------------- | ---------------------------- | ---------------------------------------------------- |
| `file`      | `source.path`, `source.format`              | `sink.path`, `sink.format` | `register_file_io`           | see the note on parquet and feather                  |
| `rdbms`     | `source.table` or `resource.uri`            | `sink.table`               | `register_rdbms_io`          | `di-effect-adapters[sqlalchemy]` when a URL is given |
| `duckdb`    | `source.table` or `resource.uri`            | `sink.table`               | `register_duckdb_io`         | `di-effect-adapters[duckdb]`                         |
| `dolphindb` | `resource.uri`                              | `sink.table`               | `register_dolphindb_io`      | `di-effect-adapters[dolphindb]`                      |
| `s3`        | `source.uri`, `source.format`               | `sink.uri`, `sink.format`  | `register_object_store_io`   | `di-effect-adapters[boto3]`                          |
| `oss`       | `source.uri`, `source.format`               | `sink.uri`, `sink.format`  | `register_object_store_io`   | `di-effect-adapters[oss]`                            |
| `ftp`       | `source.uri`, `source.format`               | `sink.uri`, `sink.format`  | `register_object_store_io`   | none (standard library)                              |
| `sftp`      | `source.uri`, `source.format`               | `sink.uri`, `sink.format`  | `register_object_store_io`   | `di-effect-data[sftp]`                               |
| `api`       | `source.url`                                | not a sink                 | `register_api_io`            | `di-effect-data[api]` for the `httpx` transport      |
| `redis`     | `source.uri`                                | not a sink                 | `register_redis_snapshot_io` | `di-effect-adapters[redis]`                          |
| `kafka`     | `source.params` or `source.uri`             | not a sink                 | `register_kafka_io`          | `di-effect-data[kafka]`                              |
| `binlog`    | `source.path`, `source.format`, `source.pk` | not a sink                 | `register_binlog_io`         | none                                                 |
| `memmap`    | `source.path`                               | `sink.path`                | `register_memmap_io`         | `di-effect-data[memmap]`                             |

- The registration functions live under `di_effect_data.io.connectors.registration`, except
  `register_kafka_io` (`di_effect_data.io.streaming.kafka.registration`) and `register_memmap_io`
  (`di_effect_data.memmap.runtime.io`).
- The clients that these kinds open are in `di-effect-adapters`: S3, OSS, FTP and SFTP under
  `di_effect_adapters.storage`, the HTTP request in `di_effect_adapters.network.http`, the SQLite
  connection of the `rdbms` kind without a URL in `di_effect_adapters.database.backends.sqlite`,
  Redis in `di_effect_adapters.cache.redis` and Kafka in `di_effect_adapters.messaging.kafka`. The
  `di-effect-data` extras `sftp`, `api` and `kafka` install the matching extra of
  `di-effect-adapters`.
- The file kind reads and writes `csv`, `json`, `jsonl`, `parquet` and `feather`. Parquet and
  feather need one of `di-effect-data[pyarrow]`, `di-effect-data[pandas]` and
  `di-effect-data[polars]`.
- Build the mappings with the helpers under `di_effect_data.io.spec`: `file_source`, `file_sink`,
  `rdbms_source`, `rdbms_sink`, `duckdb_source`, `duckdb_sink`, `dolphindb_source`,
  `dolphindb_sink`, `s3_source`, `s3_sink`, `oss_source`, `oss_sink`, `ftp_source`, `ftp_sink`,
  `sftp_source`, `sftp_sink`, `api_source`, `redis_source`.
- `sink.mode` is one of `append`, `overwrite`, `merge` and `defer` in the policy registry. The
  `rdbms` and `duckdb` sinks default to `append` and implement `overwrite`.
- Validation adds three requirements to the table: a `dolphindb` sink needs `sink.path` or
  `resource.uri`; a `memmap` source or sink needs `memmap.dtype` and `memmap.shape`; a `binlog`
  source needs `source.mysql.database` and `source.mysql.table`.

---

## Running a Pipeline with IO

`run_pipeline_with_io(spec, io_manager)` reads each step that has `source.type`, writes each step
that has `sink.type`, and calls any other step with its input datasets. [DSL Core](dsl.md) describes
the step helpers.

This example reads a table from a SQLite file, which the `rdbms` kind uses when no URL is given, and
writes it to a CSV file and to a DolphinDB payload file:

```python
import sqlite3
from pathlib import Path

from di_effect_data.io.connectors.registration.database.dolphindb.register import (
    register_dolphindb_io,
)
from di_effect_data.io.connectors.registration.database.rdbms.register import register_rdbms_io
from di_effect_data.io.connectors.registration.filesystem.local import register_file_io
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.file import file_sink
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline

Path("build/runtime/work/examples/data").mkdir(parents=True, exist_ok=True)
database = "build/runtime/work/examples/data/orders.sqlite"
Path(database).unlink(missing_ok=True)
with sqlite3.connect(database) as connection:
    connection.execute("create table orders (order_id integer, amount real)")
    connection.execute("insert into orders values (1, 10.0), (2, 15.5)")

io_manager = IOManager()
register_rdbms_io(io_manager)
register_file_io(io_manager)
register_dolphindb_io(io_manager)

spec = (
    pipeline("orders_export")
    .steps(
        extract_step(
            name="extract_orders",
            source=rdbms_source(table="orders", database=database),
            outputs=("orders_raw",),
        ),
        load_step(
            name="write_csv",
            inputs=("orders_raw",),
            sink=file_sink(path="build/runtime/work/examples/data/orders_export.csv", fmt="csv"),
        ),
        load_step(
            name="write_ddb_payload",
            inputs=("orders_raw",),
            sink=dolphindb_sink(
                database="dfs://warehouse",
                table="orders",
                path="build/runtime/work/examples/data/orders_ddb.json",
            ),
        ),
    )
    .build()
)
result = run_pipeline_with_io(spec, io_manager)
assert result.results["write_csv"] == 2
assert result.results["write_ddb_payload"] == 2
```

Both sinks read `orders_raw`, so the spec gets an edge from the extract step to each of them without
an explicit edge.

---

## HTTP Source

The `api` kind sends one request and retries on failure. `source.params` may hold `method` (default
`GET`), `transport` (`urllib`, the default, or `httpx`), `headers`, `timeout_s`, `encoding` and
`query`.

| Key                       | Default               | Meaning                         |
| ------------------------- | --------------------- | ------------------------------- |
| `source.retry.attempts`   | 1                     | number of attempts              |
| `source.retry.wait_s`     | 0.0                   | base wait in seconds            |
| `source.retry.backoff`    | 2.0                   | multiplier between attempts     |
| `source.retry.max_wait_s` | the base wait         | cap of the wait                 |
| `source.retry.jitter_s`   | 0.0                   | random addition to the wait     |
| `source.retry.on_status`  | `429,500,502,503,504` | status codes that cause a retry |

```python
from di_effect_data.io.spec.http import api_source
from di_effect_data.pipeline.dsl.steps import extract_step

extract_step(
    name="extract_api",
    source=api_source("https://api.example.com/orders", params={"timeout_s": 10}),
    metadata={
        "source.retry.attempts": 3,
        "source.retry.wait_s": 1.0,
        "source.retry.backoff": 2.0,
        "source.retry.max_wait_s": 8.0,
    },
    outputs=("orders_raw",),
)
```

---

## Connection Factories

The factories below create a client for a service. Each needs the extra named beside it. The service
tests under `tests/services/` call them against the
[integration stack](../../../tools/integration/README.md), whose values are in
[`integration.env`](../../../tools/integration/integration.env).

| Service    | Factory                                                                                  | Extra                           |
| ---------- | ---------------------------------------------------------------------------------------- | ------------------------------- |
| PostgreSQL | `create_postgres_connection` in `di_effect_adapters.database.backends.postgres`          | `di-effect-adapters[postgres]`  |
| MySQL      | `create_mysql_connection` in `di_effect_adapters.database.backends.mysql`                | `di-effect-adapters[mysql]`     |
| Redis      | `create_redis_client` in `di_effect_adapters.cache.redis`                                | `di-effect-adapters[redis]`     |
| RabbitMQ   | `create_rabbitmq_connection` in `di_effect_adapters.messaging.rabbitmq`                  | `di-effect-adapters[rabbitmq]`  |
| Kafka      | `create_kafka_producer`, `create_kafka_consumer` in `di_effect_adapters.messaging.kafka` | `di-effect-adapters[kafka]`     |
| DolphinDB  | `create_dolphindb_session` in `di_effect_adapters.database.dolphindb.sessions.factory`   | `di-effect-adapters[dolphindb]` |

The variables of the stack that the tests pass to these factories:

- PostgreSQL: `DI_EFFECT_IT_POSTGRES_USER`, `DI_EFFECT_IT_POSTGRES_PASSWORD`,
  `DI_EFFECT_IT_POSTGRES_DB`, `DI_EFFECT_IT_POSTGRES_PORT`.
- MySQL: `DI_EFFECT_IT_MYSQL_HOST`, `DI_EFFECT_IT_MYSQL_USER`, `DI_EFFECT_IT_MYSQL_PASSWORD`,
  `DI_EFFECT_IT_MYSQL_DATABASE`, `DI_EFFECT_IT_MYSQL_PORT`.
- Redis: `DI_EFFECT_IT_REDIS_PORT`.
- RabbitMQ: `DI_EFFECT_IT_RABBITMQ_USER`, `DI_EFFECT_IT_RABBITMQ_PASSWORD`,
  `DI_EFFECT_IT_RABBITMQ_PORT`.
- Kafka: `DI_EFFECT_IT_KAFKA_PORT`.
- DolphinDB: `DI_EFFECT_IT_DOLPHINDB_USER`, `DI_EFFECT_IT_DOLPHINDB_PASSWORD`,
  `DI_EFFECT_IT_DOLPHINDB_PORT`.

`create_mssql_connection`, `create_duckdb_connection` and `create_sqlalchemy_engine` exist too
(extras `mssql`, `duckdb`, `sqlalchemy`); the stack has no SQL Server.

A connection to the stack's PostgreSQL, as the service test makes it, with the stack running and its
variables in the environment:

```python
import os

from di_effect_adapters.database.backends.postgres import create_postgres_connection

dsn = (
    f"postgresql://{os.environ['DI_EFFECT_IT_POSTGRES_USER']}"
    f":{os.environ['DI_EFFECT_IT_POSTGRES_PASSWORD']}"
    f"@127.0.0.1:{os.environ['DI_EFFECT_IT_POSTGRES_PORT']}"
    f"/{os.environ['DI_EFFECT_IT_POSTGRES_DB']}"
)
connection = create_postgres_connection(dsn)
```

`uv run nox -s services` starts the stack, runs the service tests and removes the stack.

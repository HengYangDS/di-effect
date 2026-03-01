# DolphinDB In-Database Transform

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - SQL and DolphinDB](../03_SQL_DOLPHINDB.md)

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

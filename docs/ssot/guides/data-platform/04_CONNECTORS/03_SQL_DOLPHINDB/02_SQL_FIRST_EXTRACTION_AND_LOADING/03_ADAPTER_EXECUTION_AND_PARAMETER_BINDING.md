# Adapter Execution and Parameter Binding

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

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

engine = create_sqlalchemy_engine("postgresql://admin:ChangeMe_123!@localhost/db")
session_factory = create_sqlalchemy_session_factory(
    engine, autoflush=False, expire_on_commit=False
)

pool = create_postgres_pool(
    "postgres://admin:ChangeMe_123!@localhost/db", min_size=1, max_size=10
)

with connection_scope(pool) as conn:
    # run SQL with conn
    pass

# DI provider wiring (optional)
session_factory = sqlalchemy_session_factory(
    SqlAlchemyEngineConfig(url="postgresql://admin:ChangeMe_123!@localhost/db"),
    SqlAlchemySessionConfig(session_kwargs={"autoflush": False}),
)
```

Notes:

- SQLAlchemy stays optional; use it when you need ORM or dialect features.
- For MySQL/MSSQL, use `create_mysql_pool` or `create_mssql_pool` for a simple pool, or rely on
  driver-level pooling.
- Pools are provider-owned; steps receive a client/session via DI.

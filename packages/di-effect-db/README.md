# di-effect-db

Database session helpers for di-effect.

Focus:
- Session scoping for DI
- Sync and async session lifecycles
- Connector helpers for common databases and caches

Public API notes:
- `di_effect_db.sessions.scope.session_scope` binds a session to the request scope.
- `di_effect_db.sessions.async_scope.async_session_scope` supports async factories.
- `di_effect_db.sessions.scope.transaction_scope` manages commit/rollback on exit.
- `di_effect_db.sessions.async_scope.async_transaction_scope` supports async transaction lifecycles.
- `di_effect_db.sessions.pool.ResourcePool` provides a lightweight pool for non-native drivers.
- `di_effect_db.postgres.create_postgres_connection` creates a psycopg2 connection.
- `di_effect_db.postgres.create_postgres_pool` creates a psycopg2 connection pool.
- `di_effect_db.mysql.create_mysql_connection` creates a PyMySQL connection.
- `di_effect_db.mysql.create_mysql_pool` creates a lightweight MySQL pool.
- `di_effect_db.mssql.create_mssql_connection` creates a pyodbc connection.
- `di_effect_db.mssql.create_mssql_pool` creates a lightweight MSSQL pool.
- `di_effect_db.redis.create_redis_client` creates a redis-py client.
- `di_effect_db.duckdb.create_duckdb_connection` creates a DuckDB connection.
- `di_effect_db.dolphindb.client.create_dolphindb_session` creates a DolphinDB session.
- `di_effect_db.dolphindb.pool.DolphinDbSessionPool` provides pooled DolphinDB sessions.
- `di_effect_db.sql.SqlExecutor` defines the minimal SQL execution protocol.
- `di_effect_db.sql.build_sql_params` builds SQL params from metadata/runtime.
- `di_effect_db.sql.read_sql_file` loads SQL text from a file path.
- `di_effect_db.sql.resolve_sql_mode` resolves SQL mode (fetch/execute).
- `di_effect_db.sql.run_sql_step` runs SQL based on resolved mode.
- `di_effect_db.sqlalchemy.engine.create_sqlalchemy_engine` creates a SQLAlchemy engine.
- `di_effect_db.sqlalchemy.executor.SqlAlchemyExecutor` executes SQL via SQLAlchemy engines.
- `di_effect_db.sqlalchemy.executor.create_sqlalchemy_executor` builds a SQLAlchemy-backed executor.
- `di_effect_db.sqlalchemy.engine.create_sqlalchemy_session_factory` creates a SQLAlchemy session factory.
- `di_effect_db.sqlalchemy.providers.sqlalchemy_executor` builds a SQLAlchemy executor from config.
- `di_effect_db.sqlalchemy.providers.sqlalchemy_session_factory` builds a session factory from config.

Notes:
- Redis helpers target the Redis protocol; Dragonfly is compatible when you stay within core commands.

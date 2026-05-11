"""ADBC helpers.

Responsibility: Provide ADBC DBAPI connection and SQL execution adapters.
Usage: Use to run Arrow-native SQL execution via ADBC.
Boundary: No connection pooling or transaction management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_adapters.database.execution.adbc.connection import connect_adbc_dbapi
from di_effect_adapters.database.execution.adbc.connection import load_optional_dbapi
from di_effect_adapters.database.execution.adbc.cursor import close_cursor
from di_effect_adapters.database.execution.adbc.cursor import fetch_cursor_result
from di_effect_adapters.database.execution.adbc.cursor import normalize_params
from di_effect_adapters.database.execution.adbc.cursor import open_cursor
from di_effect_adapters.database.sql.execution.loading import read_sql_file
from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_ADBC_DRIVER_MANAGER
from di_effect_adapters.integrations.registry import DEPENDENCY_ADBC_DRIVER_POSTGRESQL
from di_effect_adapters.integrations.registry import DEPENDENCY_ADBC_DRIVER_SQLITE
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Types and Constants
# ============================================================================

_ADBC_DRIVER_MANAGER = adapter_optional_dependency(DEPENDENCY_ADBC_DRIVER_MANAGER)
_ADBC_POSTGRES = adapter_optional_dependency(DEPENDENCY_ADBC_DRIVER_POSTGRESQL)
_ADBC_SQLITE = adapter_optional_dependency(DEPENDENCY_ADBC_DRIVER_SQLITE)

# ============================================================================
# Public API
# ============================================================================


@frozen
class AdbcExecutor:
    """SQL executor backed by an ADBC DBAPI connection."""

    connection: DynamicValue

    def execute_sql(self, sql: str, params: Optional[Mapping[str, object]] = None) -> Optional[int]:
        """Execute a SQL statement."""
        sql = normalize_non_empty_str(sql, field='sql')
        params = normalize_params(params)
        cursor = open_cursor(self.connection)
        try:
            cursor.execute(sql, params)
            return getattr(cursor, 'rowcount', None)
        finally:
            close_cursor(cursor)

    def fetch_sql(self, sql: str, params: Optional[Mapping[str, object]] = None) -> object:
        """Execute a SQL query and fetch results."""
        sql = normalize_non_empty_str(sql, field='sql')
        params = normalize_params(params)
        cursor = open_cursor(self.connection)
        try:
            cursor.execute(sql, params)
            return fetch_cursor_result(cursor)
        finally:
            close_cursor(cursor)

    def execute_path(self, path: str, params: Mapping[str, object]) -> Optional[int]:
        """Execute a SQL file from disk."""
        return self.execute_sql(read_sql_file(path), params)

    def fetch_path(self, path: str, params: Mapping[str, object]) -> object:
        """Execute a SQL file and fetch results."""
        return self.fetch_sql(read_sql_file(path), params)


def create_adbc_executor(connection: DynamicValue) -> AdbcExecutor:
    """Create an ADBC-backed SQL executor."""
    return AdbcExecutor(connection=connection)


def load_adbc_dbapi(module: Optional[object] = None) -> object:
    """Load the ADBC driver manager DBAPI module."""
    return load_optional_dbapi(
        module=module,
        dependency=_ADBC_DRIVER_MANAGER,
        feature='di_effect_adapters.database.execution.adbc.executor',
        missing_attr_message='adbc_driver_manager.dbapi not found',
    )


def load_adbc_postgres_dbapi(module: Optional[object] = None) -> object:
    """Load the ADBC PostgreSQL DBAPI module."""
    return load_optional_dbapi(
        module=module,
        dependency=_ADBC_POSTGRES,
        feature='di_effect_adapters.database.execution.adbc.executor',
        missing_attr_message='adbc_driver_postgresql.dbapi not found',
    )


def load_adbc_sqlite_dbapi(module: Optional[object] = None) -> object:
    """Load the ADBC SQLite DBAPI module."""
    return load_optional_dbapi(
        module=module,
        dependency=_ADBC_SQLITE,
        feature='di_effect_adapters.database.execution.adbc.executor',
        missing_attr_message='adbc_driver_sqlite.dbapi not found',
    )


def connect_adbc(
    *,
    driver: Optional[str] = None,
    uri: Optional[str] = None,
    db_kwargs: Optional[Mapping[str, object]] = None,
    conn_kwargs: Optional[Mapping[str, object]] = None,
    dbapi: Optional[object] = None,
    autocommit: bool = False,
) -> object:
    """Connect using ADBC DBAPI."""
    return connect_adbc_dbapi(
        driver=driver,
        uri=uri,
        db_kwargs=db_kwargs,
        conn_kwargs=conn_kwargs,
        dbapi=dbapi,
        dbapi_loader=load_adbc_dbapi,
        autocommit=autocommit,
    )

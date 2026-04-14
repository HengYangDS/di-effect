"""ADBC helpers.

Responsibility: Provide ADBC DBAPI connection and SQL execution adapters.
Usage: Use to run Arrow-native SQL execution via ADBC.
Boundary: No connection pooling or transaction management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional

from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional import optional
from di_effect_core.optional import require_callable
from di_effect_adapters.db.sql import read_sql_file

# ============================================================================
# Dependency Guard
# ============================================================================

_ADBC_DRIVER_MANAGER = optional(
    'adbc-driver-manager',
    import_path='adbc_driver_manager',
)
_ADBC_POSTGRES = optional(
    'adbc-driver-postgresql',
    import_path='adbc_driver_postgresql',
)
_ADBC_SQLITE = optional(
    'adbc-driver-sqlite',
    import_path='adbc_driver_sqlite',
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AdbcExecutor',
    'connect_adbc',
    'create_adbc_executor',
    'load_adbc_dbapi',
    'load_adbc_postgres_dbapi',
    'load_adbc_sqlite_dbapi',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class AdbcExecutor:
    """SQL executor backed by an ADBC DBAPI connection.

    Attributes:
        connection (Any): Active ADBC DBAPI connection.
    """

    connection: Any

    def execute_sql(self, sql: str, params: Optional[Mapping[str, object]] = None) -> Optional[int]:
        """Execute a SQL statement.

        Args:
            sql (str): SQL statement to execute.
            params (Optional[Mapping[str, object]]): Optional parameter mapping.

        Returns:
            Optional[int]: Row count if available, otherwise `None`.
        """
        sql = normalize_non_empty_str(sql, field='sql')
        params = _normalize_params(params)
        cursor = _open_cursor(self.connection)
        try:
            cursor.execute(sql, params)
            return getattr(cursor, 'rowcount', None)
        finally:
            _close_cursor(cursor)

    def fetch_sql(self, sql: str, params: Optional[Mapping[str, object]] = None) -> object:
        """Execute a SQL query and fetch results.

        Args:
            sql (str): SQL statement to execute.
            params (Optional[Mapping[str, object]]): Optional parameter mapping.

        Returns:
            object: Arrow table or DBAPI `fetchall` result.

        Raises:
            AttributeError: If the cursor has no supported fetch method.
        """
        sql = normalize_non_empty_str(sql, field='sql')
        params = _normalize_params(params)
        cursor = _open_cursor(self.connection)
        try:
            cursor.execute(sql, params)
            fetch_arrow = getattr(cursor, 'fetch_arrow_table', None)
            if callable(fetch_arrow):
                return fetch_arrow()
            fetchall = getattr(cursor, 'fetchall', None)
            if callable(fetchall):
                return fetchall()
        finally:
            _close_cursor(cursor)
        raise AttributeError('adbc cursor fetch method not found')

    def execute_path(self, path: str, params: Mapping[str, object]) -> Optional[int]:
        """Execute a SQL file from disk.

        Args:
            path (str): Path to SQL file.
            params (Mapping[str, object]): Parameter mapping for the SQL file.

        Returns:
            Optional[int]: Row count if available, otherwise `None`.
        """
        return self.execute_sql(read_sql_file(path), params)

    def fetch_path(self, path: str, params: Mapping[str, object]) -> object:
        """Execute a SQL file and fetch results.

        Args:
            path (str): Path to SQL file.
            params (Mapping[str, object]): Parameter mapping for the SQL file.

        Returns:
            object: Arrow table or DBAPI `fetchall` result.
        """
        return self.fetch_sql(read_sql_file(path), params)


def create_adbc_executor(connection: Any) -> AdbcExecutor:
    """Create an ADBC-backed SQL executor.

    Args:
        connection (Any): Active ADBC DBAPI connection.

    Returns:
        AdbcExecutor: Executor bound to the provided connection.
    """
    return AdbcExecutor(connection=connection)


def load_adbc_dbapi(module: Optional[object] = None) -> object:
    """Load the ADBC driver manager DBAPI module.

    Args:
        module (Optional[object]): Optional module override for testing.

    Returns:
        object: ADBC driver manager DBAPI module.

    Raises:
        AttributeError: If the driver manager module does not expose `dbapi`.
    """
    if module is not None:
        return module
    manager = _ADBC_DRIVER_MANAGER.require('di_effect_adapters.db.adbc')
    dbapi = getattr(manager, 'dbapi', None)
    if dbapi is None:
        raise AttributeError('adbc_driver_manager.dbapi not found')
    return dbapi


def load_adbc_postgres_dbapi(module: Optional[object] = None) -> object:
    """Load the ADBC PostgreSQL DBAPI module.

    Args:
        module (Optional[object]): Optional module override for testing.

    Returns:
        object: ADBC PostgreSQL DBAPI module.

    Raises:
        AttributeError: If the PostgreSQL driver module does not expose `dbapi`.
    """
    if module is not None:
        return module
    driver = _ADBC_POSTGRES.require('di_effect_adapters.db.adbc')
    dbapi = getattr(driver, 'dbapi', None)
    if dbapi is None:
        raise AttributeError('adbc_driver_postgresql.dbapi not found')
    return dbapi


def load_adbc_sqlite_dbapi(module: Optional[object] = None) -> object:
    """Load the ADBC SQLite DBAPI module.

    Args:
        module (Optional[object]): Optional module override for testing.

    Returns:
        object: ADBC SQLite DBAPI module.

    Raises:
        AttributeError: If the SQLite driver module does not expose `dbapi`.
    """
    if module is not None:
        return module
    driver = _ADBC_SQLITE.require('di_effect_adapters.db.adbc')
    dbapi = getattr(driver, 'dbapi', None)
    if dbapi is None:
        raise AttributeError('adbc_driver_sqlite.dbapi not found')
    return dbapi


def connect_adbc(
    *,
    driver: Optional[str] = None,
    uri: Optional[str] = None,
    db_kwargs: Optional[Mapping[str, object]] = None,
    conn_kwargs: Optional[Mapping[str, object]] = None,
    dbapi: Optional[object] = None,
    autocommit: bool = False,
) -> object:
    """Connect using ADBC DBAPI.

    Args:
        driver (Optional[str]): Optional driver path or identifier.
        uri (Optional[str]): Optional connection URI.
        db_kwargs (Optional[Mapping[str, object]]): Optional database keyword arguments.
        conn_kwargs (Optional[Mapping[str, object]]): Optional connection keyword arguments.
        dbapi (Optional[object]): Optional DBAPI module override.
        autocommit (bool): Whether the returned connection should autocommit.

    Returns:
        object: ADBC DBAPI connection instance.

    Raises:
        ValueError: If `driver` is required but missing.

    Notes:
        - When using adbc_driver_manager.dbapi, driver is required.
        - For driver-specific DBAPI modules, pass dbapi and omit driver.
    """
    dbapi = load_adbc_dbapi(dbapi)
    connect = getattr(dbapi, 'connect', None)
    connect = require_callable(connect, message='adbc dbapi connect not found')
    if uri is not None:
        uri = normalize_non_empty_str(uri, field='uri')

    dbapi_name = str(getattr(dbapi, '__name__', ''))
    if driver is None and 'adbc_driver_manager' in dbapi_name:
        raise ValueError('driver is required when using adbc_driver_manager.dbapi')
    if driver is not None:
        driver = normalize_non_empty_str(driver, field='driver')
        return connect(
            driver=driver,
            uri=uri,
            db_kwargs=dict(db_kwargs or {}),
            conn_kwargs=dict(conn_kwargs or {}),
            autocommit=autocommit,
        )
    if uri is None:
        return connect()
    return connect(uri)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_params(params: Optional[Mapping[str, object]]) -> Mapping[str, object]:
    """Normalize params.

    Args:
        params (Optional[Mapping[str, object]]): Optional SQL parameter mapping.

    Returns:
        Mapping[str, object]: Normalized SQL parameter mapping.

    Raises:
        TypeError: If `params` is not a mapping.
    """
    if params is None:
        return {}
    if not isinstance(params, Mapping):
        raise TypeError('params must be a mapping')
    return dict(params)


def _open_cursor(connection: Any) -> Any:
    """Open a DBAPI cursor.

    Args:
        connection (Any): Active DBAPI connection.

    Returns:
        Any: Open DBAPI cursor.

    Raises:
        AttributeError: If the connection cannot provide a cursor.
    """
    cursor_factory = getattr(connection, 'cursor', None)
    cursor_factory = require_callable(cursor_factory, message='adbc connection cursor not found')
    cursor = cursor_factory()
    if cursor is None:
        raise AttributeError('adbc connection cursor not available')
    return cursor


def _close_cursor(cursor: Any) -> None:
    """Close cursor when possible.

    Args:
        cursor (Any): DBAPI cursor to close.
    """
    closer = getattr(cursor, 'close', None)
    if callable(closer):
        try:
            closer()
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return

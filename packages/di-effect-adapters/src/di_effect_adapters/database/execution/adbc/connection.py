"""Connection helpers for ADBC execution.

Responsibility: Resolve optional ADBC DBAPI modules and open connections.
Usage: Import within ADBC executor surfaces that connect through DBAPI modules.
Boundary: No cursor lifecycle or SQL execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.core import require_callable

# ============================================================================
# Public API
# ============================================================================


def load_optional_dbapi(
    *,
    module: object | None,
    dependency: OptionalDependency,
    feature: str,
    missing_attr_message: str,
) -> object:
    """Resolve an optional dependency to its DBAPI module."""
    if module is not None:
        return module
    driver = dependency.require(feature)
    dbapi = getattr(driver, "dbapi", None)
    if dbapi is None:
        raise AttributeError(missing_attr_message)
    return dbapi


def connect_adbc_dbapi(
    *,
    driver: str | None,
    uri: str | None,
    db_kwargs: Mapping[str, object] | None,
    conn_kwargs: Mapping[str, object] | None,
    dbapi: object | None,
    dbapi_loader: Callable[[object | None], object],
    autocommit: bool,
) -> object:
    """Open a connection using an ADBC-compatible DBAPI module."""
    dbapi = dbapi_loader(dbapi)
    connect = getattr(dbapi, "connect", None)
    connect = require_callable(connect, message="adbc dbapi connect not found")
    if uri is not None:
        uri = normalize_non_empty_str(uri, field="uri")

    dbapi_name = str(getattr(dbapi, "__name__", ""))
    if driver is None and "adbc_driver_manager" in dbapi_name:
        raise ValueError("driver is required when using adbc_driver_manager.dbapi")
    if driver is not None:
        driver = normalize_non_empty_str(driver, field="driver")
        return connect(
            driver=driver,
            uri=uri,
            db_kwargs=dict(db_kwargs or {}),
            conn_kwargs=dict(conn_kwargs or {}),
            autocommit=autocommit,
        )
    if uri is None and not db_kwargs and not conn_kwargs and not autocommit:
        return connect()
    options: dict[str, object] = {}
    if db_kwargs:
        options["db_kwargs"] = dict(db_kwargs)
    if conn_kwargs:
        options["conn_kwargs"] = dict(conn_kwargs)
    if autocommit:
        options["autocommit"] = True
    if uri is None:
        return connect(**options)
    return connect(uri, **options)

"""DuckLake research-dataset helpers for the canonical data package.

Responsibility: Provide the research zone's dataset semantics over a DuckLake catalog.
Usage: Use to attach a catalog, write a dataset, read it at a snapshot, and list snapshots.
Boundary: No catalog provisioning, dataset protection, or extension management; no transaction of
its own.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Callable
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import cast
from uuid import uuid4

from attrs import frozen

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_DUCKDB

# ============================================================================
# Types and Constants
# ============================================================================

_DUCKDB = data_runtime_optional_dependency(DEPENDENCY_DUCKDB)
_EXTENSION = "ducklake"
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_APPEND = "append"
_REPLACE = "replace"
_REDACTED_CATALOG = "<catalog>"
_REDACTED_DATA_PATH = "<data-path>"


class DuckLakeError(RuntimeError):
    """A DuckLake operation failed, described without its catalog connection string."""


@frozen
class DuckLakeSnapshot:
    """One recorded state of a DuckLake catalog.

    Attributes:
        snapshot_id: The version a read pins.
        snapshot_time: When the catalog recorded it, in the catalog's own clock.
        schema_version: The catalog's schema version at that moment.
        changes: The catalog's own record of what the snapshot changed.
    """

    snapshot_id: int
    snapshot_time: object
    schema_version: int
    changes: object


# ============================================================================
# Public API
# ============================================================================


def connect_ducklake(
    *,
    catalog: str,
    data_path: str,
    alias: str = "lake",
) -> object:
    """Open a DuckDB connection with one DuckLake catalog attached.

    Args:
        catalog: The catalog connection string, for example
            ``ducklake:postgres:dbname=lake host=localhost port=5432 user=… password=…``.
        data_path: The directory the catalog's data files live in.
        alias: The name the catalog is attached under.

    Returns:
        An open connection. The caller closes it.
    """
    duckdb = _duckdb()
    connect = getattr(duckdb, "connect", None)
    connect = require_callable(connect, message="duckdb.connect not found")
    connection = connect()
    return attach_ducklake(connection, catalog=catalog, data_path=data_path, alias=alias)


def attach_ducklake(
    connection: object,
    *,
    catalog: str,
    data_path: str,
    alias: str = "lake",
) -> object:
    """Load the DuckLake extension and attach one catalog to an open connection.

    Args:
        connection: An open DuckDB connection the caller owns.
        catalog: The catalog connection string.
        data_path: The directory the catalog's data files live in.
        alias: The name the catalog is attached under.

    Returns:
        The same connection.
    """
    catalog = normalize_non_empty_str(catalog, field="catalog")
    data_path = normalize_non_empty_str(data_path, field="data_path")
    alias = _identifier(alias, field="alias")
    secrets = ((catalog, _REDACTED_CATALOG), (data_path, _REDACTED_DATA_PATH))
    _execute(
        connection,
        f"INSTALL {_EXTENSION}; LOAD {_EXTENSION};",
        alias=alias,
        secrets=secrets,
    )
    _execute(
        connection,
        f"ATTACH {_literal(catalog)} AS {alias} (DATA_PATH {_literal(data_path)})",
        alias=alias,
        secrets=secrets,
    )
    return connection


def write_ducklake_dataset(
    connection: object,
    dataset: str,
    data: object,
    *,
    mode: str = _APPEND,
    alias: str = "lake",
) -> int:
    """Write one dataset in a single statement.

    The module never opens a transaction. A ``BEGIN`` issued inside one the caller already holds
    aborts it, and no DuckDB interface reports that state, so a caller that needs a read and a
    write against one consistent state opens its own transaction around both calls.

    Args:
        connection: An open DuckDB connection with the catalog attached.
        dataset: The dataset's name inside the catalog.
        data: An Arrow table, pandas or polars frame, or a Parquet path or glob.
        mode: ``"append"`` adds rows; ``"replace"`` makes the dataset hold exactly these rows, and
            creates it when it does not exist yet.
        alias: The name the catalog is attached under.

    Returns:
        The number of rows the statement wrote.
    """
    dataset = _identifier(dataset, field="dataset")
    alias = _identifier(alias, field="alias")
    mode = _checked_mode(mode)
    relation = f"{alias}.{dataset}"
    source, release = _source(connection, data)
    try:
        if mode == _APPEND:
            statement = f"INSERT INTO {relation} SELECT * FROM {source}"  # noqa: S608
        else:
            statement = f"CREATE OR REPLACE TABLE {relation} AS SELECT * FROM {source}"  # noqa: S608
        cursor = _execute(connection, statement, alias=alias, dataset=dataset)
        return _rows_written(cursor)
    finally:
        if release is not None:
            _release(connection, release)


def read_ducklake_dataset(
    connection: object,
    dataset: str,
    *,
    snapshot: int | None = None,
    as_of: datetime | str | None = None,
    alias: str = "lake",
) -> object:
    """Read one dataset, at its current state or at a pinned snapshot.

    Args:
        connection: An open DuckDB connection with the catalog attached.
        dataset: The dataset's name inside the catalog.
        snapshot: A catalog version to pin, or ``None`` for the current state.
        as_of: An instant to pin, or ``None``. Mutually exclusive with ``snapshot``.
        alias: The name the catalog is attached under.

    Returns:
        A PyArrow table.

    Raises:
        DuckLakeError: The engine refused the read, including an unknown snapshot identifier.
    """
    dataset = _identifier(dataset, field="dataset")
    alias = _identifier(alias, field="alias")
    statement = f"SELECT * FROM {alias}.{dataset}{_pin(snapshot=snapshot, as_of=as_of)}"  # noqa: S608
    return _arrow(connection, statement, alias=alias, dataset=dataset)


def list_ducklake_snapshots(
    connection: object,
    *,
    alias: str = "lake",
) -> tuple[DuckLakeSnapshot, ...]:
    """List the catalog's snapshots, oldest first.

    DuckLake numbers snapshots per catalog, not per dataset, and its change record names a file
    rather than a table for an inlined write, so a per-dataset list cannot be derived. Every
    version listed is a valid pin for any dataset in the catalog that existed at it.

    Args:
        connection: An open DuckDB connection with the catalog attached.
        alias: The name the catalog is attached under.

    Returns:
        The catalog's snapshots in version order.
    """
    alias = _identifier(alias, field="alias")
    statement = (
        f"SELECT snapshot_id, snapshot_time, schema_version, changes "  # noqa: S608
        f"FROM {alias}.snapshots() ORDER BY snapshot_id"
    )
    cursor = _execute(connection, statement, alias=alias)
    fetch = getattr(cursor, "fetchall", None)
    fetch = require_callable(fetch, message="connection.fetchall not found")
    rows = cast("Sequence[Sequence[object]]", fetch())
    return tuple(
        DuckLakeSnapshot(
            snapshot_id=cast("int", row[0]),
            snapshot_time=row[1],
            schema_version=cast("int", row[2]),
            changes=row[3],
        )
        for row in rows
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _duckdb() -> object:
    """Resolve duckdb."""
    return _DUCKDB.require("di_effect_data.io.storage.ducklake")


def _checked_mode(mode: str) -> str:
    """Return a canonical write mode."""
    mode = normalize_non_empty_str(mode, field="mode")
    if mode not in (_APPEND, _REPLACE):
        raise ValueError(f"mode must be {_APPEND!r} or {_REPLACE!r}, not {mode!r}")
    return mode


def _identifier(value: str, *, field: str) -> str:
    """Return a value that can stand as a plain SQL identifier."""
    value = normalize_non_empty_str(value, field=field)
    if _IDENTIFIER.match(value) is None:
        raise ValueError(f"{field} must be a plain SQL identifier, not {value!r}")
    return value


def _literal(value: str) -> str:
    """Return a value as a quoted SQL string literal."""
    return "'" + value.replace("'", "''") + "'"


def _pin(*, snapshot: int | None, as_of: datetime | str | None) -> str:
    """Return the snapshot-selection clause of a read, or nothing for the current state."""
    if snapshot is not None and as_of is not None:
        raise ValueError("pass snapshot or as_of, not both")
    if snapshot is not None:
        if isinstance(snapshot, bool) or not isinstance(snapshot, int) or snapshot < 0:
            raise ValueError("snapshot must be a non-negative integer")
        return f" AT (VERSION => {snapshot})"
    if as_of is not None:
        return f" AT (TIMESTAMP => TIMESTAMP {_literal(_instant(as_of))})"
    return ""


def _instant(value: datetime | str) -> str:
    """Return an instant as a timestamp DuckDB parses."""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    return normalize_non_empty_str(value, field="as_of")


def _source(connection: object, data: object) -> tuple[str, str | None]:
    """Return a relation a statement can read the data from, and the view to release."""
    if isinstance(data, str | Path):
        return f"read_parquet({_literal(str(data))})", None
    name = f"_ducklake_source_{uuid4().hex}"
    register = getattr(connection, "register", None)
    register = require_callable(register, message="connection.register not found")
    register(name, data)
    return name, name


def _release(connection: object, name: str) -> None:
    """Drop a registered source view, ignoring a connection that no longer holds it."""
    unregister = getattr(connection, "unregister", None)
    if callable(unregister):
        unregister(name)


def _rows_written(cursor: object) -> int:
    """Return the row count a write statement reports."""
    fetchone = getattr(cursor, "fetchone", None)
    if not callable(fetchone):
        return 0
    row = fetchone()
    if not row:
        return 0
    return cast("int", row[0])


def _execute(
    connection: object,
    statement: str,
    *,
    alias: str,
    dataset: str | None = None,
    secrets: Sequence[tuple[str, str]] = (),
) -> object:
    """Run one statement, re-raising an engine error with the catalog string redacted."""
    execute = getattr(connection, "execute", None)
    execute = require_callable(execute, message="connection.execute not found")
    return _attempt(execute, statement, alias=alias, dataset=dataset, secrets=secrets)


def _arrow(connection: object, statement: str, *, alias: str, dataset: str) -> object:
    """Read one statement as an Arrow table, without copying the rows through Python."""
    sql = getattr(connection, "sql", None)
    if callable(sql):
        relation = _attempt(sql, statement, alias=alias, dataset=dataset)
        to_arrow = require_callable(
            getattr(relation, "to_arrow_table", None),
            message="relation.to_arrow_table not found",
        )
        return _attempt(to_arrow, alias=alias, dataset=dataset)
    cursor = _execute(connection, statement, alias=alias, dataset=dataset)
    to_arrow = require_callable(
        getattr(cursor, "to_arrow_table", None),
        message="connection.to_arrow_table not found",
    )
    return _attempt(to_arrow, alias=alias, dataset=dataset)


def _attempt(
    operation: Callable[..., object],
    *arguments: object,
    alias: str,
    dataset: str | None = None,
    secrets: Sequence[tuple[str, str]] = (),
) -> object:
    """Call the engine once, re-raising its error with the catalog string redacted."""
    error_type = _error_type()
    try:
        return operation(*arguments)
    except error_type as exc:
        raise DuckLakeError(_failure(alias, dataset, exc, secrets)) from None


def _error_type() -> type[BaseException]:
    """Return duckdb's error class."""
    error_type = getattr(_duckdb(), "Error", None)
    if isinstance(error_type, type) and issubclass(error_type, BaseException):
        return error_type
    raise DuckLakeError("duckdb.Error not found")


def _failure(
    alias: str,
    dataset: str | None,
    exc: BaseException,
    secrets: Sequence[tuple[str, str]],
) -> str:
    """Describe a failed operation without repeating its catalog connection string."""
    target = f"dataset {dataset!r} via catalog {alias!r}" if dataset else f"catalog {alias!r}"
    detail = str(exc)
    for secret, placeholder in secrets:
        if secret:
            detail = detail.replace(secret, placeholder)
    first_line = detail.splitlines()[0] if detail else type(exc).__name__
    return f"ducklake {target} failed: {first_line}"

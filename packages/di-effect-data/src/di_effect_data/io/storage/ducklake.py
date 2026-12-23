"""DuckLake research-dataset helpers for the canonical data package.

Responsibility: Provide the research zone's dataset semantics over a DuckLake catalog.
Usage: Use to attach a catalog, write a dataset, read it at a snapshot, list snapshots, run a
read-and-write that a conflicting writer may refuse, and replace a dataset's partitions.
Boundary: No catalog provisioning, dataset protection, or extension management; the one transaction
it opens is the one ``run_ducklake_transaction`` exists to own.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Callable
from collections.abc import Sequence
from contextlib import suppress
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
# The second line of the message DuckDB gives a commit that DuckLake refused for a conflict.
_CONFLICT = "Transaction conflict"
# What it says instead when another commit took the next snapshot and no retry was allowed.
_OVERTAKEN = "Exceeded the maximum retry count of 0 "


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


@frozen
class DuckLakeCommit[T]:
    """A transaction ``run_ducklake_transaction`` committed.

    Attributes:
        value: What the work returned in the attempt that committed.
        attempts: How many transactions it took; more than one when another writer committed a
            conflicting change first.
    """

    value: T
    attempts: int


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

    It never opens a transaction. A ``BEGIN`` issued inside one the caller already holds aborts it,
    and no DuckDB interface reports that state, so a caller that needs a read and a write against
    one consistent state runs both through ``run_ducklake_transaction``.

    Args:
        connection: An open DuckDB connection with the catalog attached.
        dataset: The dataset's name inside the catalog, or ``namespace.table`` for a table in a
            namespace schema.
        data: An Arrow table, pandas or polars frame, or a Parquet path or glob.
        mode: ``"append"`` adds rows; ``"replace"`` makes the dataset hold exactly these rows, and
            creates it, and its namespace schema, when they do not exist yet.
        alias: The name the catalog is attached under.

    Returns:
        The number of rows the statement wrote.
    """
    dataset = _qualified(dataset, field="dataset")
    alias = _identifier(alias, field="alias")
    mode = _checked_mode(mode)
    source, release = _source(connection, data)
    try:
        return _write(connection, source, mode=mode, alias=alias, dataset=dataset)
    finally:
        if release is not None:
            _release(connection, release)


def replace_ducklake_partitions(
    connection: object,
    dataset: str,
    data: object,
    *,
    column: str,
    values: Sequence[object],
    alias: str = "lake",
    prepare: Callable[[], None] | None = None,
) -> int:
    """Make the named partitions of a dataset hold exactly the given rows.

    It deletes every row whose ``column`` holds one of ``values``, then appends ``data``. Those are
    two statements, so outside a transaction a reader could see the partitions empty; call it
    inside the one ``run_ducklake_transaction`` opens. DuckLake records the delete for its conflict
    check even when it matches no row, and refuses a delete from a table another transaction
    inserted into, so of two transactions that replace partitions of one dataset at once, only one
    commits.

    Args:
        connection: An open DuckDB connection with the catalog attached, inside a transaction.
        dataset: The dataset's name inside the catalog, or ``namespace.table``; it must exist.
        data: The new rows, in any form ``write_ducklake_dataset`` accepts.
        column: The partition column.
        values: The partitions to replace. A value without rows in ``data`` leaves its partition
            empty.
        alias: The name the catalog is attached under.
        prepare: Called once the rows are accepted and before any write, to create the dataset
            when absent.

    Returns:
        The number of rows appended.

    Raises:
        ValueError: ``values`` is empty, or ``data`` holds a row whose ``column`` is not among
            them; nothing has been written.
    """
    dataset = _qualified(dataset, field="dataset")
    column = _identifier(column, field="column")
    alias = _identifier(alias, field="alias")
    named = tuple(values)
    if not named:
        raise ValueError("values must name at least one partition")
    placeholders = ", ".join("?" for _ in named)
    source, release = _source(connection, data)
    try:
        ((stray,),) = _rows(
            connection,
            f"SELECT count(*) FROM {source}"  # noqa: S608 - identifiers validated, values bound
            f" WHERE {column} IS NULL OR {column} NOT IN ({placeholders})",
            alias=alias,
            dataset=dataset,
            parameters=named,
        )
        if stray:
            raise ValueError(
                f"data holds {stray} rows whose {column} is not among the named values"
            )
        if prepare is not None:
            prepare()
        _execute(
            connection,
            f"DELETE FROM {alias}.{dataset} WHERE {column} IN ({placeholders})",  # noqa: S608
            alias=alias,
            dataset=dataset,
            parameters=named,
        )
        return _write(connection, source, mode=_APPEND, alias=alias, dataset=dataset)
    finally:
        if release is not None:
            _release(connection, release)


def run_ducklake_transaction[T](
    connection: object,
    work: Callable[[object], T],
    *,
    attempts: int = 3,
    alias: str = "lake",
) -> DuckLakeCommit[T]:
    """Run a read-and-write in one transaction, again from a fresh read when a conflict refuses it.

    DuckLake refuses a conflicting transaction at its commit, not at the statement that caused it,
    and DuckDB then ends the transaction itself. This function owns the transaction: it issues
    ``BEGIN``, calls ``work`` with the connection, and commits. When the commit is refused for a
    conflict, ``work`` runs again from the start in a new transaction, so it reads what the other
    writer committed.

    The connection must hold no open transaction, since a ``BEGIN`` inside one aborts it. ``work``
    must neither commit nor roll back, and must fetch every result it starts.

    Args:
        connection: An open DuckDB connection with the catalog attached.
        work: Reads and writes through the connection and returns a value; called once per attempt.
        attempts: The most transactions to try, at least one.
        alias: The name the catalog is attached under.

    Returns:
        The value of the attempt that committed, and how many attempts it took.

    Raises:
        DuckLakeError: Every commit was refused for a conflict, or a commit was refused for
            another reason.
    """
    alias = _identifier(alias, field="alias")
    if isinstance(attempts, bool) or not isinstance(attempts, int) or attempts < 1:
        raise ValueError("attempts must be a positive integer")
    for attempt in range(1, attempts + 1):
        _execute(connection, "BEGIN TRANSACTION", alias=alias)
        try:
            value = work(connection)
        except BaseException:
            _roll_back(connection)
            raise
        if _committed(connection, alias=alias):
            return DuckLakeCommit(value=value, attempts=attempt)
    raise DuckLakeError(
        f"ducklake catalog {alias!r} refused the commit for a conflict on all {attempts} attempts"
    )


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
        dataset: The dataset's name inside the catalog, or ``namespace.table``.
        snapshot: A catalog version to pin, or ``None`` for the current state.
        as_of: An instant to pin, or ``None``. Mutually exclusive with ``snapshot``.
        alias: The name the catalog is attached under.

    Returns:
        A PyArrow table.

    Raises:
        DuckLakeError: The engine refused the read, including an unknown snapshot identifier.
    """
    dataset = _qualified(dataset, field="dataset")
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
    rows = _rows(connection, statement, alias=alias)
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


def _qualified(value: str, *, field: str) -> str:
    """Return ``name`` or ``namespace.name``, each part a plain SQL identifier."""
    value = normalize_non_empty_str(value, field=field)
    parts = value.split(".")
    if len(parts) not in (1, 2) or any(_IDENTIFIER.match(part) is None for part in parts):
        raise ValueError(f"{field} must be a plain identifier or namespace.name, not {value!r}")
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


def _write(connection: object, source: str, *, mode: str, alias: str, dataset: str) -> int:
    """Append a source's rows to a dataset, or make the dataset hold exactly them."""
    relation = f"{alias}.{dataset}"
    if mode == _APPEND:
        statement = f"INSERT INTO {relation} SELECT * FROM {source}"  # noqa: S608
        cursor = _execute(connection, statement, alias=alias, dataset=dataset)
        return _rows_written(cursor)
    if "." in dataset:
        namespace = dataset.split(".", 1)[0]
        _execute(
            connection,
            f"CREATE SCHEMA IF NOT EXISTS {alias}.{namespace}",
            alias=alias,
            dataset=dataset,
        )
    statement = f"CREATE OR REPLACE TABLE {relation} AS SELECT * FROM {source}"  # noqa: S608
    cursor = _execute(connection, statement, alias=alias, dataset=dataset)
    return _rows_written(cursor)


def _committed(connection: object, *, alias: str) -> bool:
    """Commit the open transaction; return ``False`` when DuckLake refused it for a conflict."""
    execute = getattr(connection, "execute", None)
    execute = require_callable(execute, message="connection.execute not found")
    try:
        execute("COMMIT")
    except _error_type() as exc:
        if _is_conflict(exc):
            return False
        raise DuckLakeError(_failure(alias, None, exc, ())) from None
    return True


def _is_conflict(exc: BaseException) -> bool:
    """Whether a refused commit lost to another transaction's commit."""
    conflict_type = getattr(_duckdb(), "TransactionException", None)
    if not (isinstance(conflict_type, type) and isinstance(exc, conflict_type)):
        return False
    return _CONFLICT in str(exc) or _OVERTAKEN in str(exc)


def _roll_back(connection: object) -> None:
    """Roll back the open transaction, keeping the caller's error if the rollback fails too."""
    execute = getattr(connection, "execute", None)
    execute = require_callable(execute, message="connection.execute not found")
    with suppress(_error_type()):
        execute("ROLLBACK")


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
    parameters: Sequence[object] = (),
) -> object:
    """Run one statement, re-raising an engine error with the catalog string redacted."""
    execute = getattr(connection, "execute", None)
    execute = require_callable(execute, message="connection.execute not found")
    arguments = (statement, list(parameters)) if parameters else (statement,)
    return _attempt(execute, *arguments, alias=alias, dataset=dataset, secrets=secrets)


def _rows(
    connection: object,
    statement: str,
    *,
    alias: str,
    dataset: str | None = None,
    parameters: Sequence[object] = (),
) -> Sequence[Sequence[object]]:
    """Run one query and fetch every row, so the connection holds no unfinished result."""
    cursor = _execute(connection, statement, alias=alias, dataset=dataset, parameters=parameters)
    fetch = getattr(cursor, "fetchall", None)
    fetch = require_callable(fetch, message="connection.fetchall not found")
    return cast("Sequence[Sequence[object]]", _attempt(fetch, alias=alias, dataset=dataset))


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

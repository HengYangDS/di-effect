"""DuckDB calls shared by the lakehouse modules.

Responsibility: Run statements and queries with an engine error turned into a ``LakeError``, ask
whether a catalog table exists, create a declared table in its namespace schema, and hold
registered rows under a fresh name for one block.
Usage: Internal to the lakehouse package.
Boundary: No connection lifecycle and no transaction; the caller owns both.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Generator
from collections.abc import Sequence
from contextlib import contextmanager
from contextlib import suppress
from typing import cast
from uuid import uuid4

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.storage.lakehouse._sql import quoted
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_DUCKDB

# ============================================================================
# Types and Constants
# ============================================================================

_DUCKDB = data_runtime_optional_dependency(DEPENDENCY_DUCKDB)
_REFUSAL = "duckdb refused a lakehouse statement"

# ============================================================================
# Private Helpers
# ============================================================================


def execute(
    connection: object,
    statement: str,
    parameters: Sequence[object] = (),
    *,
    refusal: str = _REFUSAL,
) -> DynamicValue:
    """Run one statement and return its cursor, turning an engine error into a ``LakeError``."""
    try:
        return _run(connection, statement, parameters)
    except _duckdb_error() as exc:
        raise LakeError(f"{refusal}: {_first_line(exc)}") from None


def fetch(
    connection: object,
    statement: str,
    parameters: Sequence[object] = (),
    *,
    refusal: str = _REFUSAL,
) -> list[tuple[object, ...]]:
    """Run one query and fetch every row, turning an engine error into a ``LakeError``."""
    try:
        return [tuple(row) for row in _run(connection, statement, parameters).fetchall()]
    except _duckdb_error() as exc:
        raise LakeError(f"{refusal}: {_first_line(exc)}") from None


def count(connection: object, statement: str, parameters: Sequence[object] = ()) -> int:
    """Run one aggregate query and return its single count."""
    return int(cast("int", fetch(connection, statement, parameters)[0][0] or 0))


def table_exists(
    connection: object,
    name: str,
    *,
    alias: str,
    schema: str = "main",
) -> bool:
    """Return whether a table of that name exists in the catalog's named schema."""
    statement = (
        "SELECT count(*) FROM duckdb_tables()"
        " WHERE database_name = ? AND schema_name = ? AND table_name = ?"
    )
    return bool(count(connection, statement, (alias, schema, name)))


def ensure_table(connection: object, dataset: LakeDataset, *, alias: str) -> None:
    """Create the dataset's namespace schema and table when absent, partitioned by its day."""
    if table_exists(connection, dataset.name, alias=alias, schema=dataset.namespace):
        return
    relation = f"{alias}.{dataset.qualified}"
    execute(connection, f"CREATE SCHEMA IF NOT EXISTS {alias}.{dataset.namespace}")
    execute(connection, f"CREATE TABLE IF NOT EXISTS {relation} ({dataset.duckdb_columns()})")
    execute(
        connection,
        f"ALTER TABLE {relation} SET PARTITIONED BY ({quoted(dataset.partition_column)})",
    )


@contextmanager
def registered(connection: object, rows: object, *, prefix: str) -> Generator[str]:
    """Register ``rows`` under a fresh name for the block and unregister them after it."""
    name = f"{prefix}_{uuid4().hex}"
    target = cast("DynamicValue", connection)
    target.register(name, rows)
    try:
        yield name
    finally:
        # An aborted transaction can refuse the unregister; it must not hide the block's own error.
        with suppress(Exception):
            target.unregister(name)


def _run(connection: object, statement: str, parameters: Sequence[object]) -> DynamicValue:
    """Run one statement on the connection, with its parameters when it has any."""
    target = cast("DynamicValue", connection)
    if parameters:
        return target.execute(statement, list(parameters))
    return target.execute(statement)


def _duckdb_error() -> type[BaseException]:
    """Return duckdb's error class."""
    module: DynamicValue = _DUCKDB.require("di_effect_data.io.storage.lakehouse")
    return cast("type[BaseException]", module.Error)


def _first_line(exc: BaseException) -> str:
    """Return the first line of an engine error, or its type's name when it has no text."""
    text = str(exc)
    return text.splitlines()[0] if text else type(exc).__name__

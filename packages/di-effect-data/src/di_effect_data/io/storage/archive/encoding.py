r"""Encoding v1 of the archive lake, and its DuckDB rendering.

Responsibility: State encoding v1 once, render it in DuckDB's SQL, and compute a partition's digest
over its Parquet files with DuckDB.
Usage: The export verifies a staged file and the reconciliation a published one with
``duckdb_digest``; a warehouse source renders the same rule in its own dialect.
Boundary: No file layout and no warehouse access.

Encoding v1 turns one row into one line of text:

- A ``string`` is ``<UTF-8 byte length>:<value>``; a null and ``""`` both encode as ``0:``.
- An ``integer`` is its decimal form.
- A ``double`` declared at scale ``k`` is ``round(x * 10^k)``, half away from zero, as a decimal
  integer.
- A ``timestamp`` is its count of units since the epoch, at its declared unit.
- A ``date`` is its count of days since 1970-01-01.
- Any other null is an empty field.

Fields join with ``|`` in declaration order, and rows with ``\n`` in the canonical order. The
checksum is the lowercase hex MD5 of the text's UTF-8 bytes, and the watermark is the encoded
maximum of the watermark column. The length prefix keeps a ``|`` or a newline inside a value from
forging a boundary.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_core.optional.core import require_callable
from di_effect_data.io.storage.archive.dataset import ArchiveColumn
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.dataset import PartitionDigest
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_DUCKDB

if TYPE_CHECKING:
    from di_effect_core.typing.dynamic import DynamicValue

# ============================================================================
# Types and Constants
# ============================================================================

ENCODING_VERSION = "v1"

_DUCKDB = data_runtime_optional_dependency(DEPENDENCY_DUCKDB)
_EPOCH_FUNCTIONS = {"ms": "epoch_ms", "us": "epoch_us", "ns": "epoch_ns"}

# ============================================================================
# Public API
# ============================================================================


def duckdb_value_sql(column: ArchiveColumn, expression: str) -> str:
    """Return DuckDB SQL that encodes ``expression``, a value of ``column``'s kind."""
    if column.kind == "string":
        value = f"coalesce({expression}, '')"
        return f"CAST(strlen({value}) AS VARCHAR) || ':' || {value}"
    if column.kind == "integer":
        number = expression
    elif column.kind == "double":
        number = f"CAST(round({expression} * {10 ** (column.scale or 0)}) AS BIGINT)"
    elif column.kind == "timestamp":
        number = f"{_EPOCH_FUNCTIONS[column.unit or 'ms']}({expression})"
    else:
        number = f"date_diff('day', DATE '1970-01-01', {expression})"
    return f"coalesce(CAST({number} AS VARCHAR), '')"


def duckdb_row_sql(dataset: ArchiveDataset) -> str:
    """Return DuckDB SQL that encodes one row of ``dataset``."""
    return " || '|' || ".join(
        duckdb_value_sql(column, _quoted(column.name)) for column in dataset.columns
    )


def duckdb_digest(dataset: ArchiveDataset, files: Sequence[Path]) -> PartitionDigest:
    """Compute one partition's digest over its Parquet files with DuckDB.

    Raises:
        ArchiveError: DuckDB cannot read the files or encode a value in them.
    """
    duckdb = _DUCKDB.require("di_effect_data.io.storage.archive")
    order = ", ".join(_quoted(name) for name in dataset.order)
    watermark = duckdb_value_sql(
        dataset.column(dataset.watermark), f"max({_quoted(dataset.watermark)})"
    )
    paths = ", ".join(_literal(str(path)) for path in files)
    statement = (
        f"SELECT count(*), {watermark},"  # noqa: S608 - identifiers are validated, paths quoted
        f" md5(string_agg({duckdb_row_sql(dataset)}, chr(10) ORDER BY {order}))"
        f" FROM read_parquet([{paths}], hive_partitioning = false)"
    )
    connect = require_callable(getattr(duckdb, "connect", None), message="duckdb.connect not found")
    connection: DynamicValue = connect()
    try:
        row = connection.execute(statement).fetchone()
    except duckdb.Error as exc:
        detail = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
        raise ArchiveError(f"duckdb could not digest {dataset.name!r}: {detail}") from None
    finally:
        connection.close()
    rows, watermark_value, checksum = row
    return PartitionDigest(rows=int(rows), watermark=watermark_value or "", checksum=checksum or "")


# ============================================================================
# Private Helpers
# ============================================================================


def _quoted(name: str) -> str:
    """Return a validated identifier quoted for DuckDB."""
    return f'"{name}"'


def _literal(value: str) -> str:
    """Return a value as a quoted SQL string literal."""
    return "'" + value.replace("'", "''") + "'"

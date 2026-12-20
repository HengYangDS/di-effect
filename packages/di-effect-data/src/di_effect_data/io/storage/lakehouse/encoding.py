r"""Lake encoding v1, its DuckDB rendering, and the conversion between lake and warehouse types.

Responsibility: State lake encoding v1 once, render it in DuckDB's SQL, convert rows between the
lake's types and a warehouse's, and check and stamp a partition with one connection.
Usage: The export stamps the converted source rows and the written lake partition with
``duckdb_stamp`` and checks the order with ``check_order_key``; a holder converts the lake relation
with ``duckdb_converted_sql``.
Boundary: No connection lifecycle, no catalog or warehouse access.

Lake encoding v1 turns one row into one line of text:

- A ``string`` is ``<UTF-8 byte length>:<value>``; a null and ``""`` both encode as ``0:``.
- An ``integer`` is its decimal form.
- A ``double`` declared at scale ``k`` is ``round(x * 10^k)``, half away from zero, as a decimal
  integer, carried through ``DECIMAL(38, 0)`` so the scaled value may exceed ``BIGINT``.
- A ``decimal`` is its fixed-scale text, e.g. ``1.230000000`` at scale 9.
- A ``timestamp`` is its count of the declared unit (``ms`` or ``us``) since the epoch; a lake
  ``TIMESTAMP WITH TIME ZONE`` encodes its UTC instant.
- A ``date`` is its count of days since 1970-01-01.
- A ``boolean`` is ``1`` or ``0``.
- Any other null is an empty field.

Fields join with ``|`` in declaration order, and rows with ``\n`` in the declared order. The
fingerprint is the lowercase hex MD5 of the text's UTF-8 bytes, and the high-water mark is the
encoded maximum of the watermark column. The length prefix keeps a ``|`` or a newline inside a
value from forging a boundary.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.storage.lakehouse._duckdb import fetch
from di_effect_data.io.storage.lakehouse._sql import literal
from di_effect_data.io.storage.lakehouse._sql import quoted
from di_effect_data.io.storage.lakehouse.dataset import LakeColumn
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import PartitionStamp

# ============================================================================
# Types and Constants
# ============================================================================

ENCODING_VERSION = "v1"

_EPOCH_FUNCTIONS = {"ms": "epoch_ms", "us": "epoch_us"}
_DIRECTIONS = ("to_lake", "to_warehouse")

# ============================================================================
# Public API
# ============================================================================


def duckdb_value_sql(column: LakeColumn, expression: str) -> str:
    """Return DuckDB SQL that encodes ``expression``, a value of ``column``'s kind."""
    if column.kind == "string":
        value = f"coalesce({expression}, '')"
        return f"CAST(strlen({value}) AS VARCHAR) || ':' || {value}"
    if column.kind == "boolean":
        return f"coalesce(CASE WHEN {expression} THEN '1' WHEN NOT {expression} THEN '0' END, '')"
    if column.kind == "decimal":
        value = f"CAST({expression} AS VARCHAR)"
    elif column.kind == "integer":
        value = expression
    elif column.kind == "double":
        value = f"CAST(round({expression} * {10 ** (column.scale or 0)}) AS DECIMAL(38, 0))"
    elif column.kind == "timestamp":
        value = f"{_EPOCH_FUNCTIONS[column.unit or 'ms']}({expression})"
    else:
        value = f"date_diff('day', DATE '1970-01-01', {expression})"
    return f"coalesce(CAST({value} AS VARCHAR), '')"


def duckdb_row_sql(dataset: LakeDataset, *, prefix: str = "") -> str:
    """Return DuckDB SQL that encodes one row of ``dataset``; ``prefix`` qualifies each column."""
    return " || '|' || ".join(
        duckdb_value_sql(column, f"{prefix}{quoted(column.name)}") for column in dataset.columns
    )


def duckdb_converted_sql(
    dataset: LakeDataset,
    *,
    direction: str,
    prefix: str = "",
) -> str:
    """Return the select list that converts ``prefix``-qualified warehouse types either way.

    ``to_lake`` reads the source's warehouse types into the lake's: a naive timestamp becomes a
    ``TIMESTAMP WITH TIME ZONE`` in the dataset's time zone, and a decimal is cast to its declared
    precision and scale. ``to_warehouse`` reads the lake's types into a DolphinDB-bound carrier: an
    instant becomes the exchange-local naive timestamp, and a decimal becomes its fixed-scale text,
    which DolphinDB casts with ``decimal128(s, scale)``.
    """
    if direction not in _DIRECTIONS:
        raise ValueError(f"direction must be one of {_DIRECTIONS}, not {direction!r}")
    zone = literal(dataset.time_zone)
    return ", ".join(
        f"{_converted(column, f'{prefix}{quoted(column.name)}', direction=direction, zone=zone)}"
        f" AS {quoted(column.name)}"
        for column in dataset.columns
    )


def check_order_key(
    connection: object,
    dataset: LakeDataset,
    relation: str,
    *,
    day: date,
) -> None:
    """Refuse a partition whose order columns hold a null or do not identify its rows.

    Raises:
        LakeError: An order column holds a null, or two rows share an order key.
    """
    label = f"{dataset.name} {day.isoformat()}"
    nulls = " OR ".join(f"{quoted(name)} IS NULL" for name in dataset.order)
    rows, null_count = _row(
        connection,
        f"SELECT count(*), count(*) FILTER (WHERE {nulls}) FROM {relation} AS _lakehouse_rows",  # noqa: S608
        dataset=dataset,
    )
    order = ", ".join(quoted(name) for name in dataset.order)
    (keys,) = _row(
        connection,
        f"SELECT count(*) FROM (SELECT 1 FROM {relation} AS _lakehouse_rows GROUP BY {order})",  # noqa: S608
        dataset=dataset,
    )
    if int(null_count):
        raise LakeError(f"{label}: {int(null_count)} rows hold a null in the order {dataset.order}")
    if int(keys) != int(rows):
        raise LakeError(
            f"{label}: the order {dataset.order} is not a key ({int(rows)} rows, {int(keys)} keys)"
        )


def duckdb_stamp(connection: object, dataset: LakeDataset, relation: str) -> PartitionStamp:
    """Compute one partition's stamp over ``relation``, a relation in the lake's types.

    Raises:
        LakeError: DuckDB cannot read the relation or encode a value in it.
    """
    order = ", ".join(quoted(name) for name in dataset.order)
    watermark = duckdb_value_sql(
        dataset.column(dataset.watermark), f"max({quoted(dataset.watermark)})"
    )
    # Identifiers come from a validated declaration; the relation is rendered by this package.
    statement = (
        f"SELECT count(*), {watermark},"  # noqa: S608
        f" md5(coalesce(string_agg({duckdb_row_sql(dataset)}, chr(10) ORDER BY {order}), ''))"
        f" FROM {relation} AS _lakehouse_rows"
    )
    rows, high_water_mark, fingerprint = _row(connection, statement, dataset=dataset)
    return PartitionStamp(
        rows=int(rows),
        high_water_mark=high_water_mark or "",
        fingerprint=fingerprint or "",
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _converted(column: LakeColumn, name: str, *, direction: str, zone: str) -> str:
    """Return the conversion of one column to the lake or to a warehouse's carrier types."""
    if column.kind == "timestamp":
        if direction == "to_lake":
            return f"timezone({zone}, CAST({name} AS TIMESTAMP))"
        return f"CAST(timezone({zone}, {name}) AS TIMESTAMP)"
    if column.kind == "decimal" and direction == "to_warehouse":
        return f"CAST({name} AS VARCHAR)"
    return f"CAST({name} AS {column.duckdb_type()})"


def _row(connection: object, statement: str, *, dataset: LakeDataset) -> tuple[DynamicValue, ...]:
    """Run one aggregate query and return its only row; an engine error is a ``LakeError``."""
    return fetch(connection, statement, refusal=f"duckdb could not stamp {dataset.name!r}")[0]

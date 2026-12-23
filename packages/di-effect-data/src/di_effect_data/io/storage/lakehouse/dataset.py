"""Lakehouse dataset declarations.

Responsibility: Declare an exported DuckLake table: its partition column, its columns and their
kinds, its order, its watermark column and its exchange-local time zone, and render the DuckDB
types.
Usage: Declare one ``LakeDataset`` per exported table and pass it to the export, the warm-back and
the sources and targets.
Boundary: No connection, catalog or warehouse access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Literal
from zoneinfo import ZoneInfo
from zoneinfo import ZoneInfoNotFoundError

from attrs import field
from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")

type ColumnKind = Literal["string", "integer", "double", "decimal", "timestamp", "date", "boolean"]
type TimestampUnit = Literal["ms", "us"]

COLUMN_KINDS: tuple[ColumnKind, ...] = (
    "string",
    "integer",
    "double",
    "decimal",
    "timestamp",
    "date",
    "boolean",
)
# The lake stores TIMESTAMP WITH TIME ZONE, which keeps microseconds, so a nanosecond unit would
# lose digits and is refused.
TIMESTAMP_UNITS: tuple[TimestampUnit, ...] = ("ms", "us")
WATERMARK_KINDS: tuple[ColumnKind, ...] = ("timestamp", "date")
LAKE_NAMESPACES: tuple[str, ...] = ("raw", "curated", "research")
MAX_SCALE = 9
MAX_PRECISION = 38


class LakeError(RuntimeError):
    """A lakehouse operation refused, or found the lake in a state it cannot vouch for."""


@frozen
class LakeColumn:
    """One column of an exported lake table.

    Attributes:
        name: The column's name in the lake and in the warehouse source.
        kind: What the column holds, which fixes its DuckDB type and its encoding.
        scale: For a ``double``, the decimals the encoding keeps (0 to ``MAX_SCALE``); for a
            ``decimal``, its scale (0 to its precision).
        precision: For a ``decimal``, its total digits (1 to ``MAX_PRECISION``).
        unit: For a ``timestamp``, its encoding unit: ``ms`` or ``us``.
    """

    name: str
    kind: ColumnKind
    scale: int | None = None
    precision: int | None = None
    unit: TimestampUnit | None = None

    def __attrs_post_init__(self) -> None:
        """Refuse a column the lake cannot state."""
        plain_identifier(self.name, field="column name")
        if self.kind not in COLUMN_KINDS:
            raise ValueError(f"column {self.name!r}: kind must be one of {COLUMN_KINDS}")
        if self.kind == "double":
            _integer(self.scale, 0, MAX_SCALE, name=self.name, what="scale")
        elif self.kind != "decimal" and self.scale is not None:
            raise ValueError(f"column {self.name!r}: a scale belongs to a double or a decimal")
        if self.kind == "decimal":
            _integer(self.precision, 1, MAX_PRECISION, name=self.name, what="precision")
            _integer(self.scale, 0, self.precision or 0, name=self.name, what="scale")
        elif self.precision is not None:
            raise ValueError(
                f"column {self.name!r}: a precision belongs to a decimal, and only to one"
            )
        if self.kind == "timestamp":
            if self.unit not in TIMESTAMP_UNITS:
                raise ValueError(f"column {self.name!r}: unit must be one of {TIMESTAMP_UNITS}")
        elif self.unit is not None:
            raise ValueError(
                f"column {self.name!r}: a unit belongs to a timestamp, and only to one"
            )

    def duckdb_type(self) -> str:
        """Return the column's DuckDB type."""
        if self.kind == "decimal":
            return f"DECIMAL({self.precision}, {self.scale})"
        if self.kind == "timestamp":
            return "TIMESTAMP WITH TIME ZONE"
        return _DUCKDB_TYPES[self.kind]


@frozen
class LakeDataset:
    """An exported lake table: what it holds and how a partition's stamp is computed.

    Attributes:
        name: The table's name in the lake.
        namespace: The policy namespace the table lives in: ``raw`` for ODS landing, ``curated``
            for exported history or ``research`` for research-derived data.
        partition_column: The ``date`` column holding the trading day; the table is partitioned by
            it.
        columns: The table's columns, in table order.
        order: The columns that identify a row within a partition; the fingerprint sorts by them.
        watermark: The ``timestamp`` or ``date`` column whose maximum the manifest records.
        time_zone: The exchange-local IANA time zone; a naive timestamp from the source is read in
            it, and a lake instant is rendered in it for a holder.
    """

    name: str
    namespace: str
    partition_column: str
    columns: tuple[LakeColumn, ...] = field(converter=tuple)
    order: tuple[str, ...] = field(converter=tuple)
    watermark: str
    time_zone: str

    def __attrs_post_init__(self) -> None:
        """Refuse a declaration the lake cannot state."""
        plain_identifier(self.name, field="dataset name")
        if not isinstance(self.namespace, str) or self.namespace not in LAKE_NAMESPACES:
            raise ValueError(
                f"dataset {self.name!r}: namespace {self.namespace!r} must be one of"
                f" {LAKE_NAMESPACES}"
            )
        plain_identifier(self.partition_column, field="partition column")
        names = [column.name for column in self.columns]
        if not names:
            raise ValueError(f"dataset {self.name!r} declares no columns")
        if len(set(names)) != len(names):
            raise ValueError(f"dataset {self.name!r} declares a column twice")
        if self.partition_column not in names:
            raise ValueError(
                f"dataset {self.name!r}: the partition column {self.partition_column!r} is not"
                " declared"
            )
        if self.column(self.partition_column).kind != "date":
            raise ValueError(
                f"dataset {self.name!r}: the partition column {self.partition_column!r} must be a"
                " date"
            )
        if not self.order or len(set(self.order)) != len(self.order):
            raise ValueError(f"dataset {self.name!r}: order must name distinct columns")
        unknown = [name for name in self.order if name not in names]
        if unknown:
            raise ValueError(f"dataset {self.name!r}: order names undeclared columns {unknown}")
        if self.watermark not in names:
            raise ValueError(f"dataset {self.name!r}: watermark {self.watermark!r} is not declared")
        if self.column(self.watermark).kind not in WATERMARK_KINDS:
            raise ValueError(
                f"dataset {self.name!r}: watermark {self.watermark!r} must be a timestamp or a date"
            )
        _check_time_zone(self.name, self.time_zone)

    @property
    def qualified(self) -> str:
        """Return ``namespace.name``: the name that identifies the table in the catalog."""
        return f"{self.namespace}.{self.name}"

    def column(self, name: str) -> LakeColumn:
        """Return the declared column of that name."""
        for column in self.columns:
            if column.name == name:
                return column
        raise KeyError(name)

    def duckdb_columns(self) -> str:
        """Return the column definitions of ``CREATE TABLE``."""
        return ", ".join(f'"{column.name}" {column.duckdb_type()}' for column in self.columns)


@frozen
class PartitionStamp:
    """What identifies one partition's rows.

    Attributes:
        rows: The partition's row count.
        high_water_mark: The encoded maximum of the watermark column, as text.
        fingerprint: The lowercase hex MD5 of the partition's lake encoding v1 text.
    """

    rows: int
    high_water_mark: str
    fingerprint: str


def require_namespace(dataset: LakeDataset, namespace: str) -> LakeDataset:
    """Return ``dataset`` when it is declared in ``namespace``, else refuse naming its namespace.

    Raises:
        LakeError: The declaration belongs to another namespace than the writer accepts.
    """
    if dataset.namespace != namespace:
        raise LakeError(
            f"{dataset.qualified}: a {namespace} writer refuses a {dataset.namespace!r} declaration"
        )
    return dataset


def table_parts(value: str, *, field: str) -> tuple[str, str]:
    """Return the namespace and the name of a ``namespace.table``.

    Raises:
        ValueError: The value is not two plain identifiers joined by a dot.
    """
    namespace, dot, name = value.partition(".")
    if not dot or "." in name:
        raise ValueError(f"{field} must be namespace.table, not {value!r}")
    return plain_identifier(namespace, field=field), plain_identifier(name, field=field)


def plain_identifier(value: object, *, field: str) -> str:
    """Return a value that DuckDB and a warehouse accept unquoted as an identifier.

    Raises:
        ValueError: The value is not a letter or ``_`` followed by letters, digits or ``_``.
    """
    if not isinstance(value, str) or _IDENTIFIER.match(value) is None:
        raise ValueError(f"{field} must be a plain identifier, not {value!r}")
    return value


# ============================================================================
# Private Helpers
# ============================================================================

_DUCKDB_TYPES = {
    "string": "VARCHAR",
    "integer": "BIGINT",
    "double": "DOUBLE",
    "date": "DATE",
    "boolean": "BOOLEAN",
}


def _integer(value: object, low: int, high: int, *, name: str, what: str) -> None:
    """Refuse a value that is not an integer in ``low`` to ``high``."""
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"column {name!r}: {what} must be an integer from {low} to {high}")


def _check_time_zone(name: str, time_zone: object) -> None:
    """Refuse a time zone that is not an IANA zone name."""
    if not isinstance(time_zone, str) or not time_zone:
        raise ValueError(f"dataset {name!r}: time_zone must be an IANA time zone name")
    try:
        ZoneInfo(time_zone)
    except ZoneInfoNotFoundError, ValueError:
        raise ValueError(
            f"dataset {name!r}: time_zone {time_zone!r} is not an IANA time zone"
        ) from None

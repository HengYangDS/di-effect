"""Archive-lake dataset declarations.

Responsibility: Declare an archived dataset: its partition column, its columns and their kinds, its
canonical order, its watermark column, and the Arrow schema its files hold.
Usage: Declare one ``ArchiveDataset`` per warehouse dataset and pass it to the export, the
reconciliation and the source.
Boundary: No file, engine or warehouse access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Literal

from attrs import field
from attrs import frozen

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_PYARROW

# ============================================================================
# Types and Constants
# ============================================================================

_PYARROW = data_runtime_optional_dependency(DEPENDENCY_PYARROW)
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")

type ColumnKind = Literal["string", "integer", "double", "timestamp", "date"]
type TimestampUnit = Literal["ms", "us", "ns"]

COLUMN_KINDS: tuple[ColumnKind, ...] = ("string", "integer", "double", "timestamp", "date")
TIMESTAMP_UNITS: tuple[TimestampUnit, ...] = ("ms", "us", "ns")
WATERMARK_KINDS: tuple[ColumnKind, ...] = ("timestamp", "date")
MAX_SCALE = 9


class ArchiveError(RuntimeError):
    """An archive operation refused, or found the archive in a state it cannot vouch for."""


@frozen
class ArchiveColumn:
    """One column of an archived dataset.

    Attributes:
        name: The column's name in the warehouse and in the files.
        kind: What the column holds, which fixes its Arrow type and its encoding.
        scale: For a ``double``, the decimals the encoding keeps, from 0 to ``MAX_SCALE``.
        unit: For a ``timestamp``, its resolution: ``ms``, ``us`` or ``ns``.
    """

    name: str
    kind: ColumnKind
    scale: int | None = None
    unit: TimestampUnit | None = None

    def __attrs_post_init__(self) -> None:
        """Refuse a column the encoding cannot state."""
        _identifier(self.name, field="column name")
        if self.kind not in COLUMN_KINDS:
            raise ValueError(f"column {self.name!r}: kind must be one of {COLUMN_KINDS}")
        if (self.kind == "double") != (self.scale is not None):
            raise ValueError(f"column {self.name!r}: a scale belongs to a double, and only to one")
        if self.scale is not None and (
            isinstance(self.scale, bool) or not 0 <= self.scale <= MAX_SCALE
        ):
            raise ValueError(
                f"column {self.name!r}: scale must be an integer from 0 to {MAX_SCALE}"
            )
        if (self.kind == "timestamp") != (self.unit is not None):
            raise ValueError(
                f"column {self.name!r}: a unit belongs to a timestamp, and only to one"
            )
        if self.unit is not None and self.unit not in TIMESTAMP_UNITS:
            raise ValueError(f"column {self.name!r}: unit must be one of {TIMESTAMP_UNITS}")

    def canonical(self) -> dict[str, object]:
        """Return the column as the manifest records it."""
        record: dict[str, object] = {"kind": self.kind, "name": self.name}
        if self.scale is not None:
            record["scale"] = self.scale
        if self.unit is not None:
            record["unit"] = self.unit
        return record


@frozen
class ArchiveDataset:
    """An archived dataset: what its files hold and how a digest of them is computed.

    Attributes:
        name: The dataset's directory under the archive root.
        partition_column: The date column the warehouse partitions by; the Hive path carries it, so
            the files do not.
        columns: The columns the files hold, in file order.
        order: The columns whose values identify a row within a partition; the digest sorts by
            them.
        watermark: The ``timestamp`` or ``date`` column whose maximum the manifest records.
    """

    name: str
    partition_column: str
    columns: tuple[ArchiveColumn, ...] = field(converter=tuple)
    order: tuple[str, ...] = field(converter=tuple)
    watermark: str

    def __attrs_post_init__(self) -> None:
        """Refuse a declaration whose order or watermark is not one of its columns."""
        _identifier(self.name, field="dataset name")
        _identifier(self.partition_column, field="partition column")
        names = [column.name for column in self.columns]
        if not names:
            raise ValueError(f"dataset {self.name!r} declares no columns")
        if len(set(names)) != len(names):
            raise ValueError(f"dataset {self.name!r} declares a column twice")
        if self.partition_column in names:
            raise ValueError(
                f"dataset {self.name!r}: the partition column {self.partition_column!r} is carried"
                " by the path and must not be declared as a file column"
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

    def column(self, name: str) -> ArchiveColumn:
        """Return the declared column of that name."""
        for column in self.columns:
            if column.name == name:
                return column
        raise KeyError(name)

    def arrow_schema(self) -> object:
        """Return the Arrow schema the dataset's files hold (requires pyarrow)."""
        pyarrow = _PYARROW.require("di_effect_data.io.storage.archive")
        return pyarrow.schema(
            [(column.name, _arrow_type(pyarrow, column)) for column in self.columns]
        )


@frozen
class PartitionDigest:
    """What a source or a second engine says about one partition.

    Attributes:
        rows: The partition's row count.
        watermark: The encoded maximum of the watermark column.
        checksum: The lowercase hex MD5 of the partition's canonical encoding.
    """

    rows: int
    watermark: str
    checksum: str


# ============================================================================
# Private Helpers
# ============================================================================


def _identifier(value: object, *, field: str) -> str:
    """Return a value that both engines accept unquoted as an identifier."""
    if not isinstance(value, str) or _IDENTIFIER.match(value) is None:
        raise ValueError(f"{field} must be a plain identifier, not {value!r}")
    return value


def _arrow_type(module: DynamicValue, column: ArchiveColumn) -> object:
    """Return the Arrow type of one column."""
    if column.kind == "string":
        return module.string()
    if column.kind == "integer":
        return module.int64()
    if column.kind == "double":
        return module.float64()
    if column.kind == "timestamp":
        return module.timestamp(column.unit)
    return module.date32()

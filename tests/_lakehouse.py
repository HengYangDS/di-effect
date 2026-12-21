"""Lakehouse test helpers: a declaration, hard source rows, a reference stamp and a lake double.

The reference stamp renders lake encoding v1 in plain Python, independently of DuckDB, so a test
can check the engine's stamp against a third account of the same rows. ``LakeConnection`` wraps a
real in-memory DuckDB connection attached under the lake alias: it records the statements and the
catalog options, stands in for the two DuckLake statements a plain DuckDB catalog lacks, and turns
row markers into typed temporary tables where a warehouse session would return pandas frames.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import re
from collections.abc import Mapping
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC
from datetime import date
from datetime import datetime
from datetime import timedelta
from decimal import ROUND_HALF_UP
from decimal import Decimal
from zoneinfo import ZoneInfo

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.storage.lakehouse.dataset import LakeColumn
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import PartitionStamp

# ============================================================================
# Test Data
# ============================================================================

FIRST = date(2026, 1, 2)
SECOND = date(2026, 1, 5)
TODAY = date(2026, 1, 6)

BARS = LakeDataset(
    name="bars",
    namespace="curated",
    partition_column="dt",
    columns=(
        LakeColumn("symbol", "string"),
        LakeColumn("ts", "timestamp", unit="ms"),
        LakeColumn("price", "decimal", precision=18, scale=4),
        LakeColumn("ratio", "double", scale=4),
        LakeColumn("volume", "integer"),
        LakeColumn("note", "string"),
        LakeColumn("flagged", "boolean"),
        LakeColumn("trade_day", "date"),
        LakeColumn("dt", "date"),
    ),
    order=("symbol", "ts"),
    watermark="ts",
    time_zone="Asia/Shanghai",
)

# The warehouse types the source returns: naive exchange-local timestamps and exact decimals.
SOURCE_TYPES: dict[str, str] = {
    "symbol": "VARCHAR",
    "ts": "TIMESTAMP",
    "price": "DECIMAL(38, 9)",
    "ratio": "DOUBLE",
    "volume": "BIGINT",
    "note": "VARCHAR",
    "flagged": "BOOLEAN",
    "trade_day": "DATE",
    "dt": "DATE",
}

# The lake types the declaration renders, in table order.
LAKE_TYPES: dict[str, str] = {
    "symbol": "VARCHAR",
    "ts": "TIMESTAMP WITH TIME ZONE",
    "price": "DECIMAL(18, 4)",
    "ratio": "DOUBLE",
    "volume": "BIGINT",
    "note": "VARCHAR",
    "flagged": "BOOLEAN",
    "trade_day": "DATE",
    "dt": "DATE",
}

_EPOCH = datetime(1970, 1, 1)  # noqa: DTZ001 - the reference works in naive UTC
_EPOCH_DAY = date(1970, 1, 1)
_UNIT_MICROSECONDS = {"ms": 1000, "us": 1}
_OPTION = re.compile(r"CALL \w+\.set_option\('([^']+)', (.+)\)")
_OPTIONS = re.compile(r"SELECT option_name, value FROM \w+\.options\(\) WHERE scope = 'GLOBAL'")
_PIN = re.compile(r" AT \(VERSION => (\d+)\)")


@dataclass(frozen=True)
class Rows:
    """Rows with their DuckDB column types, standing in for a pandas frame a session returns."""

    columns: Mapping[str, str]
    values: tuple[tuple[object, ...], ...]


# ============================================================================
# Public API
# ============================================================================


class MemorySource:
    """A warehouse held in memory, returning rows in the source's own types."""

    def __init__(self, days: Sequence[date] = (FIRST, SECOND, TODAY)) -> None:
        self.rows: dict[date, list[dict[str, object]]] = {day: hard_rows(day) for day in days}
        self.description: dict[str, str] = {"engine": "memory", "version": "1"}

    def describe(self) -> dict[str, str]:
        return dict(self.description)

    def partitions(self, dataset: LakeDataset, through: date) -> list[date]:
        return [day for day in self.rows if day <= through]

    def fetch(self, dataset: LakeDataset, day: date) -> object:
        return source_rows(self.rows[day])


def hard_rows(day: date) -> list[dict[str, object]]:
    """Return rows of BARS for one day that hold every case two engines could disagree on."""
    at = datetime(day.year, day.month, day.day, 9, 30)  # noqa: DTZ001 - naive by design
    return [
        # A tie at the declared scale: 0.03125 x 10^4 = 312.5 rounds to 313.
        _bar("000001.SZ", at, Decimal("1.2300"), 0.03125, 100, "plain", True, day),
        # A negative tie, a null integer, null strings, a null decimal and a null double.
        _bar(
            "000001.SZ",
            at + timedelta(minutes=1),
            Decimal("0.0000"),
            -2.00005,
            None,
            None,
            False,
            day,
        ),
        # A sub-second timestamp, an empty string, a negative decimal and a null boolean.
        _bar(
            "600000.SH",
            at + timedelta(milliseconds=123),
            Decimal("-1.2300"),
            10.5,
            0,
            "",
            None,
            day,
        ),
        # A large decimal and double, and a string holding both separators.
        _bar(
            "600000.SH",
            at + timedelta(seconds=61),
            Decimal("12345678901234.5678"),
            1e9,
            7,
            "x|y\nz",
            True,
            day,
        ),
        # A string outside ASCII, whose length is counted in bytes, and a null decimal.
        _bar("浦发银行", at, None, None, 300, "中文", False, day),
    ]


def source_rows(rows: Sequence[Mapping[str, object]]) -> Rows:
    """Return warehouse-typed rows as a row marker."""
    return Rows(SOURCE_TYPES, tuple(tuple(row[name] for name in SOURCE_TYPES) for row in rows))


def lake_rows(rows: Sequence[Mapping[str, object]]) -> Rows:
    """Return rows in the lake's types as a row marker: instants aware, decimals exact."""
    zone = ZoneInfo(BARS.time_zone)
    values: list[tuple[object, ...]] = []
    for row in rows:
        converted: list[object] = []
        for name in LAKE_TYPES:
            value = row[name]
            if name == "ts" and isinstance(value, datetime) and value.tzinfo is None:
                value = value.replace(tzinfo=zone)
            converted.append(value)
        values.append(tuple(converted))
    return Rows(LAKE_TYPES, tuple(values))


def reference_stamp(
    dataset: LakeDataset,
    rows: Sequence[Mapping[str, object]],
) -> PartitionStamp:
    """Return lake encoding v1's stamp of ``rows``, computed in plain Python.

    Naive timestamps are read in the dataset's exchange-local time zone, as the lake conversation
    does; aware timestamps are taken as their UTC instant.
    """
    ordered = sorted(rows, key=lambda row: tuple(row[name] for name in dataset.order))  # type: ignore[misc]
    text = "\n".join(
        "|".join(_encoded(dataset, column, row[column.name]) for column in dataset.columns)
        for row in ordered
    )
    watermark_column = dataset.column(dataset.watermark)
    values = [row[dataset.watermark] for row in rows if row[dataset.watermark] is not None]
    watermark = _encoded(dataset, watermark_column, max(values)) if values else ""  # type: ignore[type-var]
    return PartitionStamp(
        rows=len(rows),
        high_water_mark=watermark,
        fingerprint=hashlib.md5(text.encode(), usedforsecurity=False).hexdigest(),
    )


class LakeConnection:
    """A real DuckDB connection attached as the lake, recording the statements sent to it."""

    def __init__(self, alias: str = "lake") -> None:
        import duckdb  # noqa: PLC0415 - present in every test environment, loaded where used

        self._duckdb = duckdb
        self.alias = alias
        self._connection = duckdb.connect()
        self._connection.execute(f"ATTACH ':memory:' AS \"{alias}\"")
        self._tables: set[str] = set()
        self.statements: list[str] = []
        self.options: list[tuple[str, str]] = []
        self.partitions: list[str] = []
        self.pins: list[int] = []

    @property
    def raw(self) -> DynamicValue:
        """Return the wrapped DuckDB connection."""
        return self._connection

    def execute(self, statement: str, parameters: Sequence[object] | None = None) -> object:
        """Record one statement and run it, answering the two DuckLake-only statements itself."""
        self.statements.append(statement)
        prefix = f"CALL {self.alias}.set_option("
        if statement.startswith(prefix):
            match = _OPTION.fullmatch(statement)
            assert match is not None, statement
            option, value = match.groups()
            self.options.append((option, value))
            return _DummyCursor()
        if " SET PARTITIONED BY (" in statement:
            self.partitions.append(statement)
            return _DummyCursor()
        options = _OPTIONS.fullmatch(statement)
        if options is not None:
            return _RowsCursor([(name, _unliteral(value)) for name, value in self.options])
        stripped = _PIN.sub(self._pin, statement)
        if parameters is not None:
            return self._connection.execute(stripped, parameters)
        return self._connection.execute(stripped)

    def sql(self, statement: str) -> object:
        """Record one relation query and return its relation."""
        self.statements.append(statement)
        stripped = _PIN.sub(self._pin, statement)
        return self._connection.sql(stripped)

    def register(self, name: str, value: object) -> None:
        """Materialize a row marker as a typed temporary table; delegate anything else."""
        if isinstance(value, Rows):
            self._materialize(name, value)
            return
        self._connection.register(name, value)

    def unregister(self, name: str) -> None:
        """Drop a table this double materialized, or unregister through DuckDB."""
        if name in self._tables:
            self._tables.remove(name)
            self._connection.execute(f'DROP TABLE IF EXISTS "{name}"')
            return
        self._connection.unregister(name)

    def close(self) -> None:
        """Close the wrapped connection."""
        self._connection.close()

    def __getattr__(self, name: str) -> object:
        return getattr(self._connection, name)

    def _pin(self, match: re.Match[str]) -> str:
        self.pins.append(int(match.group(1)))
        return ""

    def _materialize(self, name: str, rows: Rows) -> None:
        columns = list(rows.columns.items())
        if rows.values:
            select = ", ".join(f'CAST(? AS {kind}) AS "{column}"' for column, kind in columns)
            statement = " UNION ALL ".join(f"SELECT {select}" for _ in rows.values)
            parameters = [value for row in rows.values for value in row]
        else:
            select = ", ".join(f'CAST(NULL AS {kind}) AS "{column}"' for column, kind in columns)
            statement = f"SELECT {select} WHERE FALSE"
            parameters = []
        self._connection.execute(
            f'CREATE OR REPLACE TEMP TABLE "{name}" AS {statement}', parameters
        )
        self._tables.add(name)


# ============================================================================
# Private Helpers
# ============================================================================


class _DummyCursor:
    """The result of an intercepted statement."""


class _RowsCursor:
    """The result of an intercepted options query."""

    def __init__(self, rows: list[tuple[str, str]]) -> None:
        self._rows = rows

    def fetchall(self) -> list[tuple[str, str]]:
        return list(self._rows)


def _unliteral(value: str) -> str:
    """Return a recorded SQL literal's text."""
    if len(value) >= 2 and value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value


def _bar(  # noqa: PLR0913 - one argument per column of BARS
    symbol: str,
    ts: datetime,
    price: Decimal | None,
    ratio: float | None,
    volume: int | None,
    note: str | None,
    flagged: bool | None,
    day: date,
) -> dict[str, object]:
    """Return one row of BARS."""
    return {
        "symbol": symbol,
        "ts": ts,
        "price": price,
        "ratio": ratio,
        "volume": volume,
        "note": note,
        "flagged": flagged,
        "trade_day": day,
        "dt": day,
    }


def _encoded(dataset: LakeDataset, column: LakeColumn, value: object) -> str:
    """Encode one value under lake encoding v1."""
    if column.kind == "string":
        text = "" if value is None else str(value)
        return f"{len(text.encode())}:{text}"
    if value is None:
        return ""
    if column.kind == "integer":
        return str(value)
    if column.kind == "double" and isinstance(value, int | float):
        scaled = Decimal(float(value) * 10 ** (column.scale or 0))
        return str(int(scaled.to_integral_value(rounding=ROUND_HALF_UP)))
    if column.kind == "decimal":
        return format(Decimal(str(value)), f".{column.scale or 0}f")
    if column.kind == "timestamp" and isinstance(value, datetime):
        zone = ZoneInfo(dataset.time_zone)
        instant = value if value.tzinfo is not None else value.replace(tzinfo=zone)
        naive_utc = instant.astimezone(UTC).replace(tzinfo=None)
        microseconds = (naive_utc - _EPOCH) // timedelta(microseconds=1)
        return str(microseconds // _UNIT_MICROSECONDS[column.unit or "ms"])
    if column.kind == "date" and isinstance(value, date):
        return str((value - _EPOCH_DAY).days)
    if column.kind == "boolean":
        return "1" if value else "0"
    raise TypeError(f"{column.name}: cannot encode {value!r} as {column.kind}")

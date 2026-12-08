"""Archive-lake helpers for tests: a declaration, a reference encoding, and DuckDB-written files.

The reference encoding renders encoding v1 in plain Python, independently of both engines, so a
test can check DuckDB's or a warehouse's digest against a third account of the same rows.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import date
from datetime import datetime
from datetime import timedelta
from decimal import ROUND_HALF_UP
from decimal import Decimal
from pathlib import Path

from di_effect_data.io.storage.archive.dataset import ArchiveColumn
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import PartitionDigest
from di_effect_data.io.storage.archive.layout import partition_name

# ============================================================================
# Test Data
# ============================================================================

BARS = ArchiveDataset(
    name="bars",
    partition_column="dt",
    columns=(
        ArchiveColumn("instrument", "string"),
        ArchiveColumn("ts", "timestamp", unit="ms"),
        ArchiveColumn("close", "double", scale=4),
        ArchiveColumn("volume", "integer"),
        ArchiveColumn("note", "string"),
        ArchiveColumn("trade_day", "date"),
    ),
    order=("instrument", "ts"),
    watermark="ts",
)

# DuckDB's type for each column of BARS, used to write files the way the export's pyarrow would.
BARS_DUCKDB_TYPES = {
    "instrument": "VARCHAR",
    "ts": "TIMESTAMP_MS",
    "close": "DOUBLE",
    "volume": "BIGINT",
    "note": "VARCHAR",
    "trade_day": "DATE",
}

_EPOCH = datetime(1970, 1, 1)  # noqa: DTZ001 - the archive's timestamps are naive
_EPOCH_DAY = date(1970, 1, 1)
_UNIT_MICROSECONDS = {"ms": 1000, "us": 1}

# ============================================================================
# Public API
# ============================================================================


def hard_rows(day: date) -> list[dict[str, object]]:
    """Return rows of BARS for one day that hold every case two engines could disagree on."""
    at = datetime(day.year, day.month, day.day, 9, 30)  # noqa: DTZ001 - naive by design
    return [
        # A tie at the declared scale: 0.03125 x 10^4 = 312.5 rounds to 313.
        _bar("000001.SZ", at, 0.03125, 100, "plain", day),
        # A negative value, a null integer and a null string.
        _bar("000001.SZ", at + timedelta(minutes=1), -2.00005, None, None, day),
        # A sub-second timestamp and an empty string.
        _bar("600000.SH", at + timedelta(milliseconds=123), 10.5, 0, "", day),
        # A large value, and a string holding both separators.
        _bar("600000.SH", at + timedelta(seconds=61), 1e9, 7, "x|y\nz", day),
        # A string outside ASCII, whose length is counted in bytes, and a null double.
        _bar("浦发银行", at, None, 300, "中文", day),
    ]


class MemorySource:
    """A warehouse held in memory, whose digest is the reference encoding's.

    ``table`` turns a day's rows and the declared schema into what ``fetch`` returns: a real Arrow
    table where pyarrow is installed, a double elsewhere.
    """

    def __init__(
        self,
        table: Callable[[list[dict[str, object]], object], object],
        days: Sequence[date],
    ) -> None:
        self.table = table
        self.rows: dict[date, list[dict[str, object]]] = {day: hard_rows(day) for day in days}
        self.fail_fetch: date | None = None
        self.wrong_digest: date | None = None
        self.schema: object | None = None

    def describe(self) -> Mapping[str, str]:
        return {"engine": "memory", "version": "1"}

    def partitions(self, dataset: ArchiveDataset, through: date) -> Sequence[date]:
        return [day for day in self.rows if day <= through and dataset is BARS]

    def digest(self, dataset: ArchiveDataset, day: date) -> PartitionDigest:
        digest = reference_digest(dataset, self.rows[day])
        if day == self.wrong_digest:
            return PartitionDigest(rows=digest.rows, watermark=digest.watermark, checksum="0" * 32)
        return digest

    def fetch(self, dataset: ArchiveDataset, day: date) -> object:
        if day == self.fail_fetch:
            raise ConnectionError("the warehouse went away")
        return self.table(self.rows[day], self.schema or dataset.arrow_schema())


def archive_tree(root: Path) -> dict[str, bytes]:
    """Return every file of BARS under an archive root except the lock, with its bytes."""
    home = root / BARS.name
    if not home.exists():
        return {}
    return {
        path.relative_to(home).as_posix(): path.read_bytes()
        for path in sorted(home.rglob("*"))
        if path.is_file() and path.name != "_writer.lock"
    }


def published_file(root: Path, day: date) -> Path:
    """Return the path of a published day's file of BARS."""
    return root / BARS.name / partition_name(BARS, day) / "part-0.parquet"


def reference_digest(
    dataset: ArchiveDataset,
    rows: Sequence[Mapping[str, object]],
) -> PartitionDigest:
    """Return encoding v1's digest of ``rows``, computed in plain Python."""
    # Order values are non-null and of one type per column; Python's code-point order of strings
    # equals the UTF-8 byte order both engines sort by.
    ordered = sorted(rows, key=lambda row: tuple(row[name] for name in dataset.order))  # type: ignore[misc]
    text = "\n".join(
        "|".join(_encoded(column, row[column.name]) for column in dataset.columns)
        for row in ordered
    )
    watermark_column = dataset.column(dataset.watermark)
    values = [row[dataset.watermark] for row in rows if row[dataset.watermark] is not None]
    watermark = _encoded(watermark_column, max(values)) if values else ""  # type: ignore[type-var]
    return PartitionDigest(
        rows=len(rows),
        watermark=watermark,
        checksum=hashlib.md5(text.encode(), usedforsecurity=False).hexdigest(),
    )


def write_with_duckdb(path: Path, rows: Sequence[Mapping[str, object]]) -> int:
    """Write rows of BARS as one Parquet file with DuckDB, and return the file's size."""
    import duckdb  # noqa: PLC0415 - present in every test environment, loaded where used

    names = list(BARS_DUCKDB_TYPES)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect()
    try:
        columns = ", ".join(f"{name} {kind}" for name, kind in BARS_DUCKDB_TYPES.items())
        connection.execute(f"CREATE TABLE bars ({columns})")
        placeholders = ", ".join("?" for _ in names)
        connection.executemany(
            f"INSERT INTO bars VALUES ({placeholders})",  # noqa: S608 - fixed test names
            [[row[name] for name in names] for row in rows],
        )
        target = str(path).replace("'", "''")
        connection.execute(f"COPY bars TO '{target}' (FORMAT parquet)")
    finally:
        connection.close()
    return path.stat().st_size


# ============================================================================
# Private Helpers
# ============================================================================


def _bar(  # noqa: PLR0913 - one argument per column of BARS
    instrument: str,
    ts: datetime,
    close: float | None,
    volume: int | None,
    note: str | None,
    trade_day: date,
) -> dict[str, object]:
    """Return one row of BARS."""
    return {
        "instrument": instrument,
        "ts": ts,
        "close": close,
        "volume": volume,
        "note": note,
        "trade_day": trade_day,
    }


def _encoded(column: ArchiveColumn, value: object) -> str:
    """Encode one value under encoding v1."""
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
    if column.kind == "timestamp" and isinstance(value, datetime):
        microseconds = (value - _EPOCH) // timedelta(microseconds=1)
        return str(microseconds // _UNIT_MICROSECONDS[column.unit or "ms"])
    if column.kind == "date" and isinstance(value, date):
        return str((value - _EPOCH_DAY).days)
    raise TypeError(f"{column.name}: cannot encode {value!r} as {column.kind}")

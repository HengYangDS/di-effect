"""Tests for the archive lake's dataset declaration."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path

import duckdb
import pytest

import di_effect_data.io.storage.archive.dataset as dataset_module
from di_effect_data.io.storage.archive.dataset import ArchiveColumn
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.layout import partition_name
from tests._archive import BARS
from tests._archive import hard_rows
from tests._archive import write_with_duckdb

# ============================================================================
# Fakes
# ============================================================================


class FakeArrow:
    """Records the Arrow types a schema is built from."""

    def string(self) -> str:
        return "string"

    def int64(self) -> str:
        return "int64"

    def float64(self) -> str:
        return "float64"

    def timestamp(self, unit: str) -> str:
        return f"timestamp[{unit}]"

    def date32(self) -> str:
        return "date32"

    def schema(self, fields: list[tuple[str, str]]) -> list[tuple[str, str]]:
        return fields


class FakeOptional:
    def require(self, _feature: str = "") -> object:
        return FakeArrow()


def _dataset(**overrides: object) -> ArchiveDataset:
    """Return a valid declaration with some fields replaced."""
    fields: dict[str, object] = {
        "name": "bars",
        "partition_column": "dt",
        "columns": (
            ArchiveColumn("instrument", "string"),
            ArchiveColumn("ts", "timestamp", unit="ms"),
        ),
        "order": ("instrument", "ts"),
        "watermark": "ts",
    }
    fields.update(overrides)
    return ArchiveDataset(**fields)  # type: ignore[arg-type]


# ============================================================================
# Tests
# ============================================================================


def test_a_declaration_records_its_columns_canonically() -> None:
    assert [column.canonical() for column in BARS.columns] == [
        {"kind": "string", "name": "instrument"},
        {"kind": "timestamp", "name": "ts", "unit": "ms"},
        {"kind": "double", "name": "close", "scale": 4},
        {"kind": "integer", "name": "volume"},
        {"kind": "string", "name": "note"},
        {"kind": "date", "name": "trade_day"},
    ]


def test_the_arrow_schema_follows_the_column_kinds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dataset_module, "_PYARROW", FakeOptional())

    assert BARS.arrow_schema() == [
        ("instrument", "string"),
        ("ts", "timestamp[ms]"),
        ("close", "float64"),
        ("volume", "int64"),
        ("note", "string"),
        ("trade_day", "date32"),
    ]


@pytest.mark.parametrize(
    ("kind", "options", "message"),
    [
        ("double", {}, "a scale belongs to a double"),
        ("integer", {"scale": 2}, "a scale belongs to a double"),
        ("double", {"scale": 10}, "scale must be an integer from 0 to 9"),
        ("double", {"scale": True}, "scale must be an integer from 0 to 9"),
        ("timestamp", {}, "a unit belongs to a timestamp"),
        ("date", {"unit": "ms"}, "a unit belongs to a timestamp"),
        ("timestamp", {"unit": "s"}, "unit must be one of"),
        ("float", {}, "kind must be one of"),
    ],
)
def test_a_column_the_encoding_cannot_state_is_refused(
    kind: str,
    options: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        ArchiveColumn("value", kind, **options)  # type: ignore[arg-type]


def test_a_name_that_is_not_an_identifier_is_refused() -> None:
    with pytest.raises(ValueError, match="column name must be a plain identifier"):
        ArchiveColumn("close price", "integer")
    with pytest.raises(ValueError, match="dataset name must be a plain identifier"):
        _dataset(name="bars; drop")


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"columns": ()}, "declares no columns"),
        (
            {"columns": (ArchiveColumn("ts", "timestamp", unit="ms"),) * 2, "order": ("ts",)},
            "declares a column twice",
        ),
        (
            {"columns": (ArchiveColumn("dt", "date"), ArchiveColumn("ts", "timestamp", unit="ms"))},
            "carried by the path",
        ),
        ({"order": ()}, "order must name distinct columns"),
        ({"order": ("ts", "ts")}, "order must name distinct columns"),
        ({"order": ("symbol",)}, "order names undeclared columns"),
        ({"watermark": "close"}, "is not declared"),
        ({"watermark": "instrument"}, "must be a timestamp or a date"),
    ],
)
def test_a_declaration_whose_parts_do_not_fit_is_refused(
    overrides: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        _dataset(**overrides)


def test_an_undeclared_column_is_not_found() -> None:
    with pytest.raises(KeyError, match="symbol"):
        BARS.column("symbol")


def test_a_partition_directory_is_named_with_an_iso_date() -> None:
    assert partition_name(BARS, date(2026, 1, 2)) == "dt=2026-01-02"


def test_a_hive_read_types_the_partition_column_as_a_date(tmp_path: Path) -> None:
    first, second = date(2026, 1, 2), date(2026, 1, 5)
    for day in (first, second):
        write_with_duckdb(
            tmp_path / BARS.name / partition_name(BARS, day) / "part-0.parquet", hard_rows(day)
        )
    glob = str(tmp_path / BARS.name / "dt=*" / "*.parquet").replace("'", "''")
    connection = duckdb.connect()
    try:
        columns = connection.execute(
            f"DESCRIBE SELECT * FROM read_parquet('{glob}', hive_partitioning = true)"
        ).fetchall()
        typed = {row[0]: row[1] for row in columns}
        distinct = connection.execute(
            f"SELECT DISTINCT dt FROM read_parquet('{glob}', hive_partitioning = true) ORDER BY dt"
        ).fetchall()
        filtered = connection.execute(
            f"SELECT count(*) FROM read_parquet('{glob}', hive_partitioning = true)"
            " WHERE dt = DATE '2026-01-02'"
        ).fetchone()[0]
    finally:
        connection.close()

    assert typed["dt"] == "DATE"
    assert distinct == [(first,), (second,)]
    assert filtered == len(hard_rows(first))

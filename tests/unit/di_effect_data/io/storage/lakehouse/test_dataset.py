"""Tests for the lakehouse dataset declaration and its refusals."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.io.storage.lakehouse.dataset import LakeColumn
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import require_namespace
from tests._lakehouse import BARS

# ============================================================================
# Helpers
# ============================================================================


def _column(**overrides: object) -> LakeColumn:
    """Return a valid column with some fields replaced."""
    fields: dict[str, object] = {"name": "x", "kind": "string"}
    fields.update(overrides)
    return LakeColumn(**fields)  # type: ignore[arg-type]


def _dataset(**overrides: object) -> LakeDataset:
    """Return a valid declaration with some fields replaced."""
    fields: dict[str, object] = {
        "name": "bars",
        "namespace": "curated",
        "partition_column": "dt",
        "columns": (
            LakeColumn("symbol", "string"),
            LakeColumn("ts", "timestamp", unit="ms"),
            LakeColumn("dt", "date"),
        ),
        "order": ("symbol", "ts"),
        "watermark": "ts",
        "time_zone": "Asia/Shanghai",
    }
    fields.update(overrides)
    return LakeDataset(**fields)  # type: ignore[arg-type]


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ("column", "duckdb_type"),
    [
        (LakeColumn("c", "string"), "VARCHAR"),
        (LakeColumn("c", "integer"), "BIGINT"),
        (LakeColumn("c", "double", scale=4), "DOUBLE"),
        (LakeColumn("c", "decimal", precision=18, scale=4), "DECIMAL(18, 4)"),
        (LakeColumn("c", "timestamp", unit="ms"), "TIMESTAMP WITH TIME ZONE"),
        (LakeColumn("c", "timestamp", unit="us"), "TIMESTAMP WITH TIME ZONE"),
        (LakeColumn("c", "date"), "DATE"),
        (LakeColumn("c", "boolean"), "BOOLEAN"),
    ],
)
def test_each_kind_renders_its_duckdb_type(column: LakeColumn, duckdb_type: str) -> None:
    assert column.duckdb_type() == duckdb_type


def test_a_dataset_renders_its_column_definitions() -> None:
    assert BARS.duckdb_columns() == (
        '"symbol" VARCHAR, "ts" TIMESTAMP WITH TIME ZONE, "price" DECIMAL(18, 4),'
        ' "ratio" DOUBLE, "volume" BIGINT, "note" VARCHAR, "flagged" BOOLEAN,'
        ' "trade_day" DATE, "dt" DATE'
    )


def test_a_dataset_finds_its_columns() -> None:
    assert BARS.column("price") == LakeColumn("price", "decimal", precision=18, scale=4)


def test_an_undeclared_column_is_a_key_error() -> None:
    with pytest.raises(KeyError):
        BARS.column("missing")


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"name": "1bad"}, "column name must be a plain identifier"),
        ({"kind": "text"}, "kind must be one of"),
        ({"kind": "double"}, "scale must be an integer"),
        ({"kind": "double", "scale": -1}, "scale must be an integer from 0 to 9"),
        ({"kind": "double", "scale": 10}, "scale must be an integer from 0 to 9"),
        ({"kind": "double", "scale": True}, "scale must be an integer from 0 to 9"),
        ({"kind": "string", "scale": 2}, "a scale belongs to a double or a decimal"),
        ({"kind": "decimal", "scale": 2}, "precision must be an integer"),
        (
            {"kind": "decimal", "precision": 0, "scale": 0},
            "precision must be an integer from 1 to 38",
        ),
        (
            {"kind": "decimal", "precision": 39, "scale": 0},
            "precision must be an integer from 1 to 38",
        ),
        ({"kind": "decimal", "precision": 10}, "scale must be an integer"),
        (
            {"kind": "decimal", "precision": 10, "scale": 11},
            "scale must be an integer from 0 to 10",
        ),
        (
            {"kind": "decimal", "precision": 10, "scale": -1},
            "scale must be an integer from 0 to 10",
        ),
        ({"kind": "integer", "precision": 10}, "a precision belongs to a decimal"),
        ({"kind": "timestamp"}, "unit must be one of"),
        ({"kind": "timestamp", "unit": "ns"}, "unit must be one of"),
        ({"kind": "date", "unit": "ms"}, "a unit belongs to a timestamp"),
    ],
)
def test_a_column_the_lake_cannot_state_is_refused(fields: dict[str, object], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _column(**fields)


def test_a_microsecond_timestamp_column_is_accepted() -> None:
    assert _column(kind="timestamp", unit="us").duckdb_type() == "TIMESTAMP WITH TIME ZONE"


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"name": "bad-name"}, "dataset name must be a plain identifier"),
        ({"partition_column": "bad col"}, "partition column must be a plain identifier"),
        ({"columns": ()}, "declares no columns"),
        (
            {
                "columns": (
                    LakeColumn("symbol", "string"),
                    LakeColumn("symbol", "string"),
                    LakeColumn("ts", "timestamp", unit="ms"),
                    LakeColumn("dt", "date"),
                )
            },
            "declares a column twice",
        ),
        ({"partition_column": "missing"}, "the partition column 'missing' is not declared"),
        (
            {
                "partition_column": "symbol",
                "watermark": "ts",
            },
            "the partition column 'symbol' must be a date",
        ),
        ({"order": ()}, "order must name distinct columns"),
        ({"order": ("symbol", "symbol")}, "order must name distinct columns"),
        ({"order": ("symbol", "missing")}, "order names undeclared columns"),
        ({"watermark": "missing"}, "watermark 'missing' is not declared"),
        ({"watermark": "symbol"}, "watermark 'symbol' must be a timestamp or a date"),
        ({"time_zone": ""}, "time_zone must be an IANA time zone name"),
        ({"time_zone": "Mars/Olympus"}, "time_zone 'Mars/Olympus' is not an IANA time zone"),
    ],
)
def test_a_declaration_the_lake_cannot_state_is_refused(
    overrides: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        _dataset(**overrides)


def test_a_date_watermark_is_accepted() -> None:
    dataset = _dataset(watermark="dt")

    assert dataset.column(dataset.watermark).kind == "date"


def test_a_qualified_name_joins_the_namespace_and_the_name() -> None:
    assert BARS.namespace == "curated"
    assert BARS.qualified == "curated.bars"


def test_a_namespace_outside_the_set_is_refused() -> None:
    with pytest.raises(ValueError, match="namespace 'staging' must be one of"):
        _dataset(namespace="staging")


def test_a_writer_accepts_only_its_namespace() -> None:
    assert require_namespace(BARS, "curated") is BARS
    with pytest.raises(LakeError, match="curated writer refuses a 'raw' declaration"):
        require_namespace(_dataset(namespace="raw"), "curated")

"""Tests for lake encoding v1's DuckDB rendering, conversions, order check and stamp."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from datetime import timedelta

import pytest

from di_effect_data.io.storage.lakehouse.dataset import LakeColumn
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import PartitionStamp
from di_effect_data.io.storage.lakehouse.encoding import check_order_key
from di_effect_data.io.storage.lakehouse.encoding import duckdb_converted_sql
from di_effect_data.io.storage.lakehouse.encoding import duckdb_row_sql
from di_effect_data.io.storage.lakehouse.encoding import duckdb_stamp
from di_effect_data.io.storage.lakehouse.encoding import duckdb_value_sql
from tests._lakehouse import BARS
from tests._lakehouse import LAKE_TYPES
from tests._lakehouse import SOURCE_TYPES
from tests._lakehouse import LakeConnection
from tests._lakehouse import Rows
from tests._lakehouse import hard_rows
from tests._lakehouse import lake_rows
from tests._lakehouse import reference_stamp
from tests._lakehouse import source_rows

# ============================================================================
# Test Data
# ============================================================================

DAY = date(2026, 1, 2)

TO_LAKE = (
    'CAST("symbol" AS VARCHAR) AS "symbol",'
    ' timezone(\'Asia/Shanghai\', CAST("ts" AS TIMESTAMP)) AS "ts",'
    ' CAST("price" AS DECIMAL(18, 4)) AS "price",'
    ' CAST("ratio" AS DOUBLE) AS "ratio",'
    ' CAST("volume" AS BIGINT) AS "volume",'
    ' CAST("note" AS VARCHAR) AS "note",'
    ' CAST("flagged" AS BOOLEAN) AS "flagged",'
    ' CAST("trade_day" AS DATE) AS "trade_day",'
    ' CAST("dt" AS DATE) AS "dt"'
)
TO_WAREHOUSE = (
    'CAST("symbol" AS VARCHAR) AS "symbol",'
    ' CAST(timezone(\'Asia/Shanghai\', "ts") AS TIMESTAMP) AS "ts",'
    ' CAST("price" AS VARCHAR) AS "price",'
    ' CAST("ratio" AS DOUBLE) AS "ratio",'
    ' CAST("volume" AS BIGINT) AS "volume",'
    ' CAST("note" AS VARCHAR) AS "note",'
    ' CAST("flagged" AS BOOLEAN) AS "flagged",'
    ' CAST("trade_day" AS DATE) AS "trade_day",'
    ' CAST("dt" AS DATE) AS "dt"'
)


def _register(connection: LakeConnection, rows: Rows, name: str = "src") -> None:
    """Register a row marker on the lake connection as a typed temporary table."""
    connection.register(name, rows)


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ("column", "sql"),
    [
        (
            LakeColumn("s", "string"),
            "CAST(strlen(coalesce(x, '')) AS VARCHAR) || ':' || coalesce(x, '')",
        ),
        (
            LakeColumn("b", "boolean"),
            "coalesce(CASE WHEN x THEN '1' WHEN NOT x THEN '0' END, '')",
        ),
        (LakeColumn("n", "integer"), "coalesce(CAST(x AS VARCHAR), '')"),
        (
            LakeColumn("d", "double", scale=4),
            "coalesce(CAST(CAST(round(x * 10000) AS DECIMAL(38, 0)) AS VARCHAR), '')",
        ),
        (
            LakeColumn("p", "decimal", precision=18, scale=4),
            "coalesce(CAST(CAST(x AS VARCHAR) AS VARCHAR), '')",
        ),
        (LakeColumn("t", "timestamp", unit="ms"), "coalesce(CAST(epoch_ms(x) AS VARCHAR), '')"),
        (LakeColumn("t", "timestamp", unit="us"), "coalesce(CAST(epoch_us(x) AS VARCHAR), '')"),
        (
            LakeColumn("dd", "date"),
            "coalesce(CAST(date_diff('day', DATE '1970-01-01', x) AS VARCHAR), '')",
        ),
    ],
)
def test_each_kind_renders_its_rule_in_duckdb(column: LakeColumn, sql: str) -> None:
    assert duckdb_value_sql(column, "x") == sql


def test_a_row_joins_its_fields_with_the_declared_prefix() -> None:
    assert duckdb_row_sql(BARS, prefix="s.").startswith(
        "CAST(strlen(coalesce(s.\"symbol\", '')) AS VARCHAR) || ':' || coalesce(s.\"symbol\", '')"
        " || '|' || coalesce(CAST(epoch_ms(s.\"ts\") AS VARCHAR), '')"
    )


def test_the_lake_conversion_renders_each_column() -> None:
    assert duckdb_converted_sql(BARS, direction="to_lake") == TO_LAKE


def test_the_warehouse_conversion_renders_each_column() -> None:
    assert duckdb_converted_sql(BARS, direction="to_warehouse") == TO_WAREHOUSE


def test_the_conversion_accepts_a_prefix() -> None:
    assert duckdb_converted_sql(BARS, direction="to_lake", prefix="s.").startswith(
        'CAST(s."symbol" AS VARCHAR) AS "symbol",'
        ' timezone(\'Asia/Shanghai\', CAST(s."ts" AS TIMESTAMP)) AS "ts"'
    )


def test_an_unknown_direction_is_refused() -> None:
    with pytest.raises(ValueError, match="direction must be one of"):
        duckdb_converted_sql(BARS, direction="sideways")


def test_the_duckdb_stamp_agrees_with_the_reference_encoding() -> None:
    connection = LakeConnection()
    rows = hard_rows(DAY)
    _register(connection, lake_rows(rows))

    assert duckdb_stamp(connection, BARS, "src") == reference_stamp(BARS, rows)


def test_the_watermark_is_the_encoded_maximum() -> None:
    connection = LakeConnection()
    rows = hard_rows(DAY)
    _register(connection, lake_rows(rows))

    stamp = duckdb_stamp(connection, BARS, "src")

    assert stamp.rows == 5
    assert stamp.high_water_mark == reference_stamp(BARS, rows).high_water_mark
    # 09:31:01 in Asia/Shanghai is 01:31:01 UTC on the same day.
    assert stamp.high_water_mark == str(
        (datetime(2026, 1, 2, 1, 31, 1) - datetime(1970, 1, 1)) // timedelta(milliseconds=1)
    )


def test_a_rounding_tie_rounds_away_from_zero() -> None:
    connection = LakeConnection()
    rows = hard_rows(DAY)
    _register(connection, lake_rows(rows))
    line_sql = duckdb_row_sql(BARS)
    lines = [
        line
        for (line,) in connection.execute(
            f"SELECT {line_sql} FROM src ORDER BY symbol, ts"  # noqa: S608 - test SQL
        ).fetchall()
    ]

    # The first two rows of the first symbol hold 0.03125 and -2.00005 at four decimals.
    ratios = [line.split("|")[3] for line in lines[:2]]
    assert ratios == ["313", "-20001"]


def test_a_scaled_double_beyond_bigint_encodes_through_decimal() -> None:
    connection = LakeConnection()
    column = LakeColumn("turnover", "double", scale=9)

    (value,) = connection.execute(
        f"SELECT {duckdb_value_sql(column, 'a')} FROM (VALUES (1e10)) AS t(a)"  # noqa: S608
    ).fetchone()

    assert value == "10000000000000000000"


def test_a_null_string_and_an_empty_string_encode_alike() -> None:
    connection = LakeConnection()
    column = LakeColumn("s", "string")

    values = connection.execute(
        f"SELECT {duckdb_value_sql(column, 'a')} FROM (VALUES ('') , (NULL)) AS t(a)"  # noqa: S608
    ).fetchall()

    assert [value for (value,) in values] == ["0:", "0:"]


def test_a_null_of_another_kind_encodes_as_an_empty_field() -> None:
    connection = LakeConnection()
    row = connection.execute(
        f"SELECT {duckdb_row_sql(BARS)} FROM ("  # noqa: S608 - test SQL
        "SELECT NULL::VARCHAR AS symbol, NULL::TIMESTAMPTZ AS ts,"
        " NULL::DECIMAL(18, 4) AS price, NULL::DOUBLE AS ratio, NULL::BIGINT AS volume,"
        " NULL::VARCHAR AS note, NULL::BOOLEAN AS flagged, NULL::DATE AS trade_day,"
        " DATE '2026-01-02' AS dt)"
    ).fetchone()

    expected = "|".join(["0:", "", "", "", "", "0:", "", "", str((DAY - date(1970, 1, 1)).days)])
    assert row == (expected,)


def test_the_source_rows_convert_to_the_lake_types_and_stamp_alike() -> None:
    connection = LakeConnection()
    rows = hard_rows(DAY)
    _register(connection, source_rows(rows))

    connection.execute(f"CREATE TEMP TABLE converted AS SELECT {TO_LAKE} FROM src")  # noqa: S608

    assert duckdb_stamp(connection, BARS, "converted") == reference_stamp(BARS, rows)


def test_the_lake_rows_convert_to_the_warehouse_types_and_back() -> None:
    connection = LakeConnection()
    rows = hard_rows(DAY)
    _register(connection, lake_rows(rows))
    connection.execute(f"CREATE TEMP TABLE warehouse AS SELECT {TO_WAREHOUSE} FROM src")  # noqa: S608

    exported = connection.execute(
        "SELECT typeof(ts), typeof(price), ts, price FROM warehouse WHERE symbol = '000001.SZ'"
        " ORDER BY ts LIMIT 1"
    ).fetchone()

    assert exported is not None
    assert (exported[0], exported[1]) == ("TIMESTAMP", "VARCHAR")
    assert exported[2] == datetime(2026, 1, 2, 9, 30)  # noqa: DTZ001 - naive exchange-local
    assert exported[3] == "1.2300"
    assert isinstance(exported[3], str)

    values = connection.execute(
        "SELECT symbol, ts, price, ratio, volume, note, flagged, trade_day, dt FROM warehouse"
    ).fetchall()
    _register(connection, Rows(SOURCE_TYPES, tuple(values)), name="back")
    connection.execute(f"CREATE TEMP TABLE back_lake AS SELECT {TO_LAKE} FROM back")  # noqa: S608

    assert duckdb_stamp(connection, BARS, "back_lake") == reference_stamp(BARS, rows)


def test_a_microsecond_timestamp_encodes_microseconds() -> None:
    dataset = LakeDataset(
        name="ticks",
        namespace="curated",
        partition_column="dt",
        columns=(
            LakeColumn("symbol", "string"),
            LakeColumn("ts", "timestamp", unit="us"),
            LakeColumn("dt", "date"),
        ),
        order=("symbol", "ts"),
        watermark="ts",
        time_zone="Asia/Shanghai",
    )
    rows = [
        {"symbol": "600000.SH", "ts": datetime(2026, 1, 2, 9, 30, 0, 123), "dt": DAY},
        {"symbol": "000001.SZ", "ts": datetime(2026, 1, 2, 9, 30, 0, 456), "dt": DAY},
    ]
    connection = LakeConnection()
    markers = Rows(
        {
            "symbol": "VARCHAR",
            "ts": "TIMESTAMP",
            "dt": "DATE",
        },
        tuple((row["symbol"], row["ts"], row["dt"]) for row in rows),
    )
    _register(connection, markers)
    converted = duckdb_converted_sql(dataset, direction="to_lake")
    connection.execute(f"CREATE TEMP TABLE ticks AS SELECT {converted} FROM src")  # noqa: S608

    assert duckdb_stamp(connection, dataset, "ticks") == reference_stamp(dataset, rows)


def test_a_date_watermark_encodes_days() -> None:
    dataset = LakeDataset(
        name="daily",
        namespace="curated",
        partition_column="dt",
        columns=(
            LakeColumn("symbol", "string"),
            LakeColumn("dt", "date"),
        ),
        order=("symbol",),
        watermark="dt",
        time_zone="Asia/Shanghai",
    )
    rows = [
        {"symbol": "000001.SZ", "dt": date(2026, 1, 2)},
        {"symbol": "600000.SH", "dt": date(2026, 1, 5)},
    ]
    connection = LakeConnection()
    values = tuple((row["symbol"], row["dt"]) for row in rows)
    _register(connection, Rows({"symbol": "VARCHAR", "dt": "DATE"}, values))

    stamp = duckdb_stamp(connection, dataset, "src")

    assert stamp.high_water_mark == str((date(2026, 1, 5) - date(1970, 1, 1)).days)
    assert stamp == reference_stamp(dataset, rows)


def test_the_order_key_check_accepts_a_unique_non_null_order() -> None:
    connection = LakeConnection()
    _register(connection, lake_rows(hard_rows(DAY)))

    check_order_key(connection, BARS, "src", day=DAY)


def test_a_duplicate_order_key_is_refused() -> None:
    connection = LakeConnection()
    rows = hard_rows(DAY)
    _register(connection, lake_rows([*rows, rows[0]]))

    with pytest.raises(LakeError, match=r"2026-01-02: the order \('symbol', 'ts'\) is not a key"):
        check_order_key(connection, BARS, "src", day=DAY)


def test_a_null_in_an_order_column_is_refused() -> None:
    connection = LakeConnection()
    rows = hard_rows(DAY)
    rows[0]["symbol"] = None
    _register(connection, lake_rows(rows))

    with pytest.raises(LakeError, match="1 rows hold a null in the order"):
        check_order_key(connection, BARS, "src", day=DAY)


def test_an_unreadable_relation_is_a_lake_error() -> None:
    connection = LakeConnection()

    with pytest.raises(LakeError, match="duckdb could not stamp 'bars'"):
        duckdb_stamp(connection, BARS, "missing")


def test_a_stamp_compares_by_value() -> None:
    assert PartitionStamp(rows=1, high_water_mark="1", fingerprint="f") == PartitionStamp(
        rows=1, high_water_mark="1", fingerprint="f"
    )
    assert set(LAKE_TYPES) == {column.name for column in BARS.columns}

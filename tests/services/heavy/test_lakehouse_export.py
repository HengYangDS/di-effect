"""Service test of the lakehouse export and warm-back against the stack's DolphinDB.

It exports closed days from a DolphinDB DFS table into a DuckLake catalog, appends a revision,
refuses a changed row, warms the days back to another DolphinDB table and checks the recorded
marks and the holder's rows.
"""

# ============================================================================
# Imports
# ============================================================================

import uuid
from collections.abc import Iterator
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import date
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest
from attrs import evolve

import di_effect_data.io.storage.ducklake as ducklake_module
from di_effect_adapters.database.dolphindb.sessions.wrapper import DolphinDbSession
from di_effect_data.io.connectors.database.dolphindb.lakehouse import DolphinDbLakeSource
from di_effect_data.io.connectors.database.dolphindb.lakehouse import DolphinDbWarmBackTarget
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.export import MANIFEST_TABLE
from di_effect_data.io.storage.lakehouse.export import LakeExport
from di_effect_data.io.storage.lakehouse.export import export_lake
from di_effect_data.io.storage.lakehouse.warmback import WarmBack
from di_effect_data.io.storage.lakehouse.warmback import warm_back
from tests._lakehouse import BARS
from tests._lakehouse import hard_rows
from tests._lakehouse import reference_stamp

# ============================================================================
# Test Data
# ============================================================================

FIRST = date(2026, 1, 2)
SECOND = date(2026, 1, 5)
TODAY = date(2026, 1, 6)
_TEMPORAL = ("ts", "dt", "trade_day")
_SCHEMA = (
    "table(1:0, `dt`symbol`ts`price`ratio`volume`note`flagged`trade_day,"
    " [DATE, SYMBOL, TIMESTAMP, DECIMAL128(4), DOUBLE, LONG, STRING, BOOL, DATE])"
)
ADDED: dict[str, object] = {
    "symbol": "601318.SH",
    "ts": datetime(2026, 1, 5, 10, 30),  # noqa: DTZ001 - naive exchange-local by design
    "price": Decimal("9.9900"),
    "ratio": 0.5,
    "volume": 1,
    "note": "added",
    "flagged": False,
    "trade_day": SECOND,
    "dt": SECOND,
}

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def warehouse(integration_stack: Mapping[str, str]) -> Iterator[tuple[DolphinDbSession, str]]:
    """Yield a session and a DFS database holding a source and a holder table, dropped after."""
    session = DolphinDbSession(
        f"127.0.0.1:{integration_stack['DI_EFFECT_IT_DOLPHINDB_PORT']}",
        user=integration_stack["DI_EFFECT_IT_DOLPHINDB_USER"],
        password=integration_stack["DI_EFFECT_IT_DOLPHINDB_PASSWORD"],
    )
    database = f"dfs://lakehouse_{uuid.uuid4().hex[:12]}"
    session.run_inline(
        f'db = database("{database}", VALUE, 2026.01.01..2026.01.31)\n'
        f"schema = {_SCHEMA}\n"
        "db.createPartitionedTable(schema, `bars, `dt)\n"
        "db.createPartitionedTable(schema, `bars_warm, `dt)"
    )
    try:
        for day in (FIRST, SECOND, TODAY):
            _append(session, database, "bars", hard_rows(day))
        yield session, database
    finally:
        session.run_inline(f'dropDatabase("{database}")')
        session.session.close()


@pytest.fixture
def lake(tmp_path: Path) -> Iterator[tuple[object, LakeDataset]]:
    """Yield a connection to a temporary DuckLake catalog and a fresh declaration name."""
    connection = ducklake_module.connect_ducklake(
        catalog=f"ducklake:sqlite:{tmp_path / 'catalog.sqlite'}",
        data_path=str(tmp_path / "data"),
    )
    dataset = evolve(BARS, name=f"bars_{uuid.uuid4().hex[:10]}")
    try:
        yield connection, dataset
    finally:
        connection.close()


# ============================================================================
# Private Helpers
# ============================================================================


def _append(
    session: DolphinDbSession,
    database: str,
    table: str,
    rows: Sequence[Mapping[str, object]],
) -> None:
    """Append rows to a table, casting the decimal from its fixed-scale text."""
    frame = pd.DataFrame([dict(row) for row in rows])
    for column in _TEMPORAL:
        frame[column] = pd.to_datetime(frame[column])
    frame["volume"] = frame["volume"].astype("Int64")
    frame["flagged"] = frame["flagged"].map(
        lambda value: None if value is None else int(bool(value))
    )
    frame["flagged"] = frame["flagged"].astype("Int64")
    frame["price"] = frame["price"].map(lambda value: None if value is None else str(value))
    session.run_inline(
        f't = loadTable("{database}", "{table}")\n'
        "typed = select date(dt) as dt, string(symbol) as symbol, timestamp(ts) as ts,"
        " decimal128(string(price), 4) as price, double(ratio) as ratio,"
        " long(volume) as volume, string(note) as note, bool(flagged) as flagged,"
        " date(trade_day) as trade_day from data\n"
        "t.append!(typed)",
        data=frame,
    )


def _revision(
    dataset: LakeDataset,
    day: date,
    rows: Sequence[Mapping[str, object]],
    *,
    revision: int,
    version: str,
) -> tuple[object, ...]:
    """Return the manifest row a source revision of ``rows`` records."""
    stamp = reference_stamp(dataset, rows)
    return (
        day,
        revision,
        len(rows),
        stamp.high_water_mark,
        stamp.fingerprint,
        "dolphindb",
        version,
    )


def _manifest(connection: object, dataset: LakeDataset) -> list[tuple[object, ...]]:
    """Return the dataset's manifest rows in revision order."""
    return connection.execute(  # type: ignore[attr-defined]
        f"SELECT partition_day, revision, rows, high_water_mark, fingerprint,"
        f" engine, engine_version FROM lake.{MANIFEST_TABLE}"
        " WHERE dataset = ? ORDER BY partition_day, revision",
        [dataset.qualified],
    ).fetchall()


def _count(connection: object, dataset: LakeDataset, day: date) -> int:
    """Return the lake rows of one day."""
    return int(
        connection.execute(  # type: ignore[attr-defined]
            f"SELECT count(*) FROM lake.{dataset.qualified} WHERE dt = DATE '{day.isoformat()}'"
        ).fetchone()[0]
    )


def _holder_count(session: DolphinDbSession, database: str, day: date) -> int:
    """Return the holder table's rows of one day, counted on the server."""
    return int(
        session.run_inline(
            f't = loadTable("{database}", "bars_warm")\n'
            'exec count(*) from t where dt = temporalParse(params["day"], "yyyy-MM-dd")',
            {"day": day.isoformat()},
        )
    )


def _holder_max_price(session: DolphinDbSession, database: str, day: date) -> str:
    """Return the largest price the holder stores for one day, rendered on the server."""
    value = session.run_inline(
        f't = loadTable("{database}", "bars_warm")\n'
        'exec string(max(price)) from t where dt = temporalParse(params["day"], "yyyy-MM-dd")',
        {"day": day.isoformat()},
    )
    return str(value)


# ============================================================================
# Tests
# ============================================================================


def test_exported_days_carry_dolphindb_stamps_and_a_new_row_appends_a_revision(
    warehouse: tuple[DolphinDbSession, str],
    lake: tuple[object, LakeDataset],
) -> None:
    session, database = warehouse
    connection, dataset = lake
    source = DolphinDbLakeSource(session, database=database, table="bars")
    version = str(source.describe()["version"])
    assert version

    first = export_lake(connection, dataset, source, through=SECOND)

    assert first == LakeExport(published=(FIRST, SECOND), unchanged=())
    assert _manifest(connection, dataset) == [
        _revision(dataset, FIRST, hard_rows(FIRST), revision=1, version=version),
        _revision(dataset, SECOND, hard_rows(SECOND), revision=1, version=version),
    ]
    assert _count(connection, dataset, FIRST) == 5
    assert _count(connection, dataset, SECOND) == 5

    again = export_lake(connection, dataset, source, through=SECOND)
    assert again == LakeExport(published=(), unchanged=(FIRST, SECOND))

    _append(session, database, "bars", [ADDED])
    appended = export_lake(connection, dataset, source, through=SECOND, days=[SECOND])

    assert appended == LakeExport(published=(SECOND,), unchanged=())
    assert _manifest(connection, dataset) == [
        _revision(dataset, FIRST, hard_rows(FIRST), revision=1, version=version),
        _revision(dataset, SECOND, hard_rows(SECOND), revision=1, version=version),
        _revision(dataset, SECOND, [*hard_rows(SECOND), ADDED], revision=2, version=version),
    ]
    assert _count(connection, dataset, SECOND) == 6


def test_a_changed_source_row_is_refused(
    warehouse: tuple[DolphinDbSession, str],
    lake: tuple[object, LakeDataset],
) -> None:
    session, database = warehouse
    connection, dataset = lake
    source = DolphinDbLakeSource(session, database=database, table="bars")
    export_lake(connection, dataset, source, through=SECOND)
    manifest = _manifest(connection, dataset)
    replaced = hard_rows(SECOND)[0]

    session.run_inline(
        f't = loadTable("{database}", "bars")\n'
        'delete from t where symbol = params["symbol"] and ts = timestamp(params["ts"])',
        {"symbol": str(replaced["symbol"]), "ts": "2026-01-05 09:30:00"},
    )
    _append(session, database, "bars", [{**replaced, "volume": 999}])

    with pytest.raises(LakeError, match="changed or removed 1 rows of an exported partition"):
        export_lake(connection, dataset, source, through=SECOND, days=[SECOND])
    assert _count(connection, dataset, SECOND) == 5
    assert _manifest(connection, dataset) == manifest


def test_warm_back_loads_the_days_into_dolphindb_and_skips_them_on_repeat(
    warehouse: tuple[DolphinDbSession, str],
    lake: tuple[object, LakeDataset],
) -> None:
    session, database = warehouse
    connection, dataset = lake
    source = DolphinDbLakeSource(session, database=database, table="bars")
    export_lake(connection, dataset, source, through=SECOND)
    target = DolphinDbWarmBackTarget(session, database=database, table="bars_warm")

    first = warm_back(connection, dataset, target, through=SECOND)

    assert first == WarmBack(loaded=(FIRST, SECOND), unchanged=())
    for day in (FIRST, SECOND):
        stamp = reference_stamp(dataset, hard_rows(day))
        assert target.loaded(dataset, day) == (stamp.high_water_mark, stamp.fingerprint)
        assert _holder_count(session, database, day) == 5
    assert _holder_max_price(session, database, SECOND) == "12345678901234.5678"

    again = warm_back(connection, dataset, target, through=SECOND)
    assert again == WarmBack(loaded=(), unchanged=(FIRST, SECOND))

    _append(session, database, "bars", [ADDED])
    export_lake(connection, dataset, source, through=SECOND, days=[SECOND])
    reloaded = warm_back(connection, dataset, target, through=SECOND)

    assert reloaded == WarmBack(loaded=(SECOND,), unchanged=(FIRST,))
    assert _holder_count(session, database, FIRST) == 5
    assert _holder_count(session, database, SECOND) == 6
    appended = reference_stamp(dataset, [*hard_rows(SECOND), ADDED])
    assert target.loaded(dataset, SECOND) == (appended.high_water_mark, appended.fingerprint)

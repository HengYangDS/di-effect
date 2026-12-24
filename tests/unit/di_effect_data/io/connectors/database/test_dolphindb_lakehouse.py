"""Tests for the DolphinDB lakehouse source and warm-back holder, over a scripted client double."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from datetime import date

import pytest

import di_effect_data.io.connectors.database.dolphindb.lakehouse as lakehouse_module
from di_effect_data.io.connectors.database.dolphindb.lakehouse import DolphinDbLakeSource
from di_effect_data.io.connectors.database.dolphindb.lakehouse import DolphinDbWarmBackTarget
from di_effect_data.io.storage.lakehouse.dataset import LakeColumn
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.encoding import duckdb_converted_sql
from tests._lakehouse import BARS

# ============================================================================
# Test Data
# ============================================================================

COLUMNS = {
    "dt": "DATE",
    "symbol": "SYMBOL",
    "ts": "TIMESTAMP",
    "price": "DECIMAL128(4)",
    "ratio": "DOUBLE",
    "volume": "LONG",
    "note": "STRING",
    "flagged": "BOOL",
    "trade_day": "DATE",
}
TABLE = 't = loadTable(params["database"], params["table"])\n'
LEDGER = 't = loadTable(params["database"], params["ledger"])\n'
DAY = 'temporalParse(params["day"], "yyyy-MM-dd")'
PARAMS = {"database": "dfs://warehouse", "table": "bars"}
LEDGER_DDL = (
    'if (!existsTable(params["database"], params["ledger"])) {\n'
    '  database(params["database"]).createTable('
    "table(1:0, `dataset`day`revision`high_water_mark`fingerprint,"
    ' [STRING, DATE, LONG, STRING, STRING]), params["ledger"])\n'
    "}\n"
)


class ScriptedClient:
    """Answers each script the source or target sends, and records what it was asked."""

    def __init__(
        self,
        *,
        columns: Mapping[str, str | None] | None = None,
        days: tuple[str, ...] = ("2026-01-05", "2026-01-02"),
        version: str = "3.00.6 2025.11.20",
        mark: object = "0",
        frame: object = "frame",
        readback: object = "readback",
    ) -> None:
        self.columns = dict(COLUMNS if columns is None else columns)
        self._days = list(days)
        self._version = version
        self._mark = mark
        self._frame = frame
        self._readback = readback
        self.calls: list[tuple[str, Mapping[str, object] | None, object]] = []

    def run_inline(
        self,
        script: str,
        params: Mapping[str, object] | None = None,
        *,
        data: object | None = None,
    ) -> object:
        self.calls.append((script, params, data))
        if script == "version()":
            return self._version
        if "dict(d.name, d.typeString)" in script:
            return self.columns
        if 'res = "0"' in script:
            return self._mark
        if "createTable" in script:
            return None
        if "iif(isNull(r)" in script:
            return None
        if "exec name from schema(t).colDefs" in script:
            return list(self.columns)
        if "t.append!(typed)" in script:
            return self._readback
        if "exec distinct temporalFormat" in script:
            return self._days
        return self._frame

    def scripts(self) -> list[str]:
        """Return the scripts in the order they were sent."""
        return [script for script, _, _ in self.calls]


def _source(client: ScriptedClient) -> DolphinDbLakeSource:
    """Return the source bound to the scripted client's table."""
    return DolphinDbLakeSource(client, database="dfs://warehouse", table="bars")


def _target(
    client: ScriptedClient, *, ledger: str = "lake_warmback_marks"
) -> DolphinDbWarmBackTarget:
    """Return the holder bound to the scripted client's table and ledger."""
    return DolphinDbWarmBackTarget(client, database="dfs://warehouse", table="bars", ledger=ledger)


class FrameRows:
    """A row holder whose query returns a converted frame, as a relation does."""

    def __init__(self, frame: object = "converted-frame") -> None:
        self.frame = frame
        self.queries: list[tuple[str, str]] = []

    def query(self, name: str, statement: str) -> FrameRows:
        self.queries.append((name, statement))
        return self

    def fetchdf(self) -> object:
        return self.frame


class FakeConnection:
    """Records the DuckDB bridge calls the holder makes for the read-back."""

    def __init__(self, log: list[tuple[object, ...]]) -> None:
        self._log = log

    def register(self, name: str, frame: object) -> None:
        self._log.append(("register", name, frame))

    def sql(self, statement: str) -> object:
        self._log.append(("sql", statement))
        return self

    def to_arrow_table(self) -> object:
        self._log.append(("to_arrow_table",))
        return "arrow-table"

    def close(self) -> None:
        self._log.append(("close",))


class FakeDuckDb:
    """Stands in for the duckdb module."""

    def __init__(self, log: list[tuple[object, ...]]) -> None:
        self._log = log

    def connect(self) -> FakeConnection:
        return FakeConnection(self._log)


class FakeOptional:
    """Stands in for an optional dependency whose module is present."""

    def __init__(self, module: object) -> None:
        self._module = module

    def require(self, _feature: str = "") -> object:
        return self._module


# ============================================================================
# Tests: Source
# ============================================================================


def test_the_engine_and_version_are_reported() -> None:
    assert _source(ScriptedClient()).describe() == {"engine": "dolphindb", "version": "3.00.6"}


def test_an_empty_version_is_reported_as_empty_text() -> None:
    client = ScriptedClient(version="")

    assert _source(client).describe() == {"engine": "dolphindb", "version": ""}


def test_partitions_list_the_days_up_to_through_in_order() -> None:
    client = ScriptedClient()

    days = _source(client).partitions(BARS, date(2026, 1, 5))

    assert days == (date(2026, 1, 2), date(2026, 1, 5))
    script, params, data = next(
        call for call in client.calls if "exec distinct temporalFormat" in call[0]
    )
    assert script == (
        f'{TABLE}exec distinct temporalFormat(dt, "yyyy-MM-dd") from t'
        f' where dt <= temporalParse(params["through"], "yyyy-MM-dd")'
    )
    assert params == {**PARAMS, "through": "2026-01-05"}
    assert data is None


def test_fetch_selects_the_declared_columns_of_one_day() -> None:
    client = ScriptedClient()

    assert _source(client).fetch(BARS, date(2026, 1, 2)) == "frame"
    script, params, data = client.calls[-1]
    assert script == (
        f"{TABLE}select symbol, ts, price, ratio, volume, note, flagged, trade_day, dt"
        f" from t where dt = {DAY}"
    )
    assert params == {**PARAMS, "day": "2026-01-02"}
    assert data is None


def test_a_table_that_does_not_match_the_declaration_is_refused() -> None:
    client = ScriptedClient(
        columns={**COLUMNS, "ratio": "FLOAT", "ts": "NANOTIMESTAMP", "note": None},
    )

    with pytest.raises(LakeError, match="bars does not match bars:") as raised:
        _source(client).fetch(BARS, date(2026, 1, 2))

    message = str(raised.value)
    assert "ratio is FLOAT, not one of ['DOUBLE']" in message
    assert "ts is NANOTIMESTAMP, not one of ['TIMESTAMP']" in message
    assert "note is None, not one of ['STRING', 'SYMBOL']" in message


def test_a_partition_column_that_is_not_a_date_is_refused() -> None:
    client = ScriptedClient(columns={**COLUMNS, "dt": "VARCHAR"})

    with pytest.raises(LakeError, match="bars does not match bars: dt is VARCHAR"):
        _source(client).partitions(BARS, date(2026, 1, 2))


def test_a_microsecond_timestamp_has_nothing_to_match() -> None:
    dataset = LakeDataset(
        name="bars",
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
    client = ScriptedClient()

    with pytest.raises(LakeError, match=r"ts is TIMESTAMP, not one of \[\]"):
        _source(client).fetch(dataset, date(2026, 1, 2))


def test_a_source_scale_wider_than_the_declared_scale_is_refused() -> None:
    client = ScriptedClient(columns={**COLUMNS, "price": "DECIMAL128(9)"})

    with pytest.raises(LakeError, match="price has source scale 9, more than the declared 4"):
        _source(client).fetch(BARS, date(2026, 1, 2))


def test_a_source_scale_within_the_declared_scale_is_accepted() -> None:
    client = ScriptedClient(columns={**COLUMNS, "price": "DECIMAL128(2)"})

    assert _source(client).fetch(BARS, date(2026, 1, 2)) == "frame"


def test_a_decimal_type_without_a_scale_is_refused() -> None:
    client = ScriptedClient(columns={**COLUMNS, "price": "DECIMAL128"})

    with pytest.raises(LakeError, match="price has no readable source scale in DECIMAL128"):
        _source(client).fetch(BARS, date(2026, 1, 2))


def test_another_decimal_width_is_accepted() -> None:
    client = ScriptedClient(columns={**COLUMNS, "price": "DECIMAL64(4)"})

    assert _source(client).fetch(BARS, date(2026, 1, 2)) == "frame"


def test_the_table_types_are_checked_once_per_declaration() -> None:
    client = ScriptedClient()
    source = _source(client)

    source.partitions(BARS, date(2026, 1, 5))
    source.fetch(BARS, date(2026, 1, 2))

    checks = [script for script in client.scripts() if "dict(d.name, d.typeString)" in script]
    assert checks == [f"{TABLE}d = schema(t).colDefs\ndict(d.name, d.typeString)"]


def test_a_refused_declaration_is_checked_again_on_the_next_call() -> None:
    client = ScriptedClient(columns={**COLUMNS, "dt": "VARCHAR"})
    source = _source(client)

    with pytest.raises(LakeError):
        source.partitions(BARS, date(2026, 1, 2))
    with pytest.raises(LakeError):
        source.partitions(BARS, date(2026, 1, 2))

    assert sum("dict(d.name, d.typeString)" in script for script in client.scripts()) == 2


@pytest.mark.parametrize("field", ["database", "table"])
def test_the_source_refuses_an_empty_location(field: str) -> None:
    arguments = {"database": "dfs://warehouse", "table": "bars"}
    arguments[field] = " "

    with pytest.raises(ValueError, match=f"{field} must be a non-empty string"):
        DolphinDbLakeSource(ScriptedClient(), **arguments)


def test_drop_day_deletes_the_day_and_reads_it_back() -> None:
    client = ScriptedClient(frame=0)

    _source(client).drop_day(BARS, date(2026, 1, 2))

    script, params, data = client.calls[-1]
    assert script == (
        f"{TABLE}d = {DAY}\ndelete from t where dt = d\nexec count(*) from t where dt = d"
    )
    assert params == {**PARAMS, "day": "2026-01-02"}
    assert data is None


def test_drop_day_refuses_a_day_that_still_holds_rows() -> None:
    client = ScriptedClient(frame=3)

    with pytest.raises(LakeError, match="3 rows remain after the day's delete"):
        _source(client).drop_day(BARS, date(2026, 1, 2))


# ============================================================================
# Tests: Warm-back Holder
# ============================================================================


def test_the_ledger_is_created_once_and_the_mark_read() -> None:
    client = ScriptedClient(mark="1:abc123:1767346261000")
    target = _target(client)

    assert target.loaded(BARS, date(2026, 1, 2)) == ("1767346261000", "abc123")
    assert target.loaded(BARS, date(2026, 1, 2)) == ("1767346261000", "abc123")

    assert client.scripts()[0] == LEDGER_DDL
    assert client.calls[0][1] == {**PARAMS, "ledger": "lake_warmback_marks"}
    assert client.scripts()[1] == (
        f"{LEDGER}d = {DAY}\n"
        "m = select revision, high_water_mark, fingerprint from t"
        ' where dataset = params["dataset"] and day = d\n'
        'res = "0"\n'
        'if (size(m) > 0) { res = "1:" + string(m.fingerprint[imax(m.revision)])'
        ' + ":" + string(m.high_water_mark[imax(m.revision)]) }\n'
        "res"
    )
    assert client.calls[1][1] == {
        **PARAMS,
        "ledger": "lake_warmback_marks",
        "dataset": "curated.bars",
        "day": "2026-01-02",
    }
    assert sum(script == LEDGER_DDL for script in client.scripts()) == 1


def test_no_mark_is_none() -> None:
    assert _target(ScriptedClient(mark="0")).loaded(BARS, date(2026, 1, 2)) is None


def test_a_mark_returned_as_bytes_is_decoded() -> None:
    client = ScriptedClient(mark=b"1:abc123:1767346261000")

    assert _target(client).loaded(BARS, date(2026, 1, 2)) == ("1767346261000", "abc123")


def test_a_mark_that_holds_colons_is_kept_whole() -> None:
    client = ScriptedClient(mark="1:abc123:3:abc")

    assert _target(client).loaded(BARS, date(2026, 1, 2)) == ("3:abc", "abc123")


def test_a_custom_ledger_name_is_used_in_every_script() -> None:
    client = ScriptedClient()

    _target(client, ledger="marks").loaded(BARS, date(2026, 1, 2))

    assert client.calls[0][1] == {**PARAMS, "ledger": "marks"}


def test_load_replaces_the_day_and_returns_the_converted_readback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    log: list[tuple[object, ...]] = []
    monkeypatch.setattr(lakehouse_module, "_DUCKDB", FakeOptional(FakeDuckDb(log)))
    client = ScriptedClient(readback="readback-frame")
    rows = FrameRows("converted-frame")

    result = _target(client).load(BARS, date(2026, 1, 2), rows)

    assert result == "arrow-table"
    converted = duckdb_converted_sql(BARS, direction="to_warehouse")
    assert rows.queries == [("_lakehouse_rows", f"SELECT {converted} FROM _lakehouse_rows")]
    assert len(client.calls) == 2
    order, order_params, _ = client.calls[0]
    assert order == f"{TABLE}exec name from schema(t).colDefs"
    assert order_params == {**PARAMS, "ledger": "lake_warmback_marks"}
    script, params, data = client.calls[1]
    assert script == (
        f"{TABLE}d = {DAY}\n"
        "typed = select date(dt) as dt, string(symbol) as symbol, timestamp(ts) as ts,"
        " decimal128(string(price), 4) as price, double(ratio) as ratio,"
        " long(volume) as volume, string(note) as note, bool(flagged) as flagged,"
        " date(trade_day) as trade_day from data\n"
        "delete from t where dt = d\n"
        "t.append!(typed)\n"
        "select symbol, ts, price, ratio, volume, note, flagged, trade_day, dt"
        " from t where dt = d"
    )
    assert params == {**PARAMS, "ledger": "lake_warmback_marks", "day": "2026-01-02"}
    assert data == "converted-frame"
    assert log == [
        ("register", "_lakehouse_readback", "readback-frame"),
        (
            "sql",
            f"SELECT {duckdb_converted_sql(BARS, direction='to_lake')} FROM _lakehouse_readback",
        ),
        ("to_arrow_table",),
        ("close",),
    ]


def test_load_refuses_a_target_table_with_other_columns(monkeypatch: pytest.MonkeyPatch) -> None:
    log: list[tuple[object, ...]] = []
    monkeypatch.setattr(lakehouse_module, "_DUCKDB", FakeOptional(FakeDuckDb(log)))
    client = ScriptedClient(columns={**COLUMNS, "extra": "LONG"})

    with pytest.raises(LakeError, match="does not match bars: the table has columns"):
        _target(client).load(BARS, date(2026, 1, 2), FrameRows())

    assert log == []


def test_load_closes_the_bridge_when_the_readback_cannot_be_converted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FailingConnection(FakeConnection):
        def sql(self, statement: str) -> object:
            raise RuntimeError("bad conversion")

    class FailingDuckDb(FakeDuckDb):
        def connect(self) -> FakeConnection:
            return FailingConnection(self._log)

    log: list[tuple[object, ...]] = []
    monkeypatch.setattr(lakehouse_module, "_DUCKDB", FakeOptional(FailingDuckDb(log)))

    with pytest.raises(RuntimeError, match="bad conversion"):
        _target(ScriptedClient()).load(BARS, date(2026, 1, 2), FrameRows())

    assert log[-1] == ("close",)


def test_record_appends_the_next_ledger_revision() -> None:
    client = ScriptedClient()

    _target(client).record(
        BARS,
        date(2026, 1, 2),
        high_water_mark="1767346261000",
        fingerprint="abc123",
    )

    assert client.scripts()[0] == LEDGER_DDL
    script, params, data = client.calls[1]
    assert script == (
        f"{LEDGER}d = {DAY}\n"
        "r = exec max(revision) from t"
        ' where dataset = params["dataset"] and day = d\n'
        "n = iif(isNull(r), 1l, long(r) + 1)\n"
        't.append!(table(params["dataset"] as dataset, d as day, n as revision,'
        ' params["high_water_mark"] as high_water_mark,'
        ' params["fingerprint"] as fingerprint))'
    )
    assert params == {
        **PARAMS,
        "ledger": "lake_warmback_marks",
        "dataset": "curated.bars",
        "day": "2026-01-02",
        "high_water_mark": "1767346261000",
        "fingerprint": "abc123",
    }
    assert data is None


def test_record_does_not_create_the_ledger_again_after_a_read() -> None:
    client = ScriptedClient()
    target = _target(client)

    target.loaded(BARS, date(2026, 1, 2))
    target.record(BARS, date(2026, 1, 2), high_water_mark="1", fingerprint="f")

    assert sum(script == LEDGER_DDL for script in client.scripts()) == 1


@pytest.mark.parametrize("field", ["database", "table", "ledger"])
def test_the_holder_refuses_an_empty_location(field: str) -> None:
    arguments = {"database": "dfs://warehouse", "table": "bars", "ledger": "marks"}
    arguments[field] = ""

    with pytest.raises(ValueError, match=f"{field} must be a non-empty string"):
        DolphinDbWarmBackTarget(ScriptedClient(), **arguments)

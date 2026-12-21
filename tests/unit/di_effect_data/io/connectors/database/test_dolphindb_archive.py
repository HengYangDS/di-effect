"""Tests for the DolphinDB source of the archive lake, over a scripted client double."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from datetime import date

import pytest

import di_effect_data.io.connectors.database.dolphindb.archive as archive_module
import di_effect_data.io.storage.archive.dataset as dataset_module
from di_effect_data.io.connectors.database.dolphindb.archive import DolphinDbArchiveSource
from di_effect_data.io.connectors.database.dolphindb.archive import dolphindb_value_script
from di_effect_data.io.storage.archive.dataset import ArchiveColumn
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from tests._archive import BARS

# ============================================================================
# Test Data
# ============================================================================

COLUMNS = {
    "dt": "DATE",
    "instrument": "SYMBOL",
    "ts": "TIMESTAMP",
    "close": "DOUBLE",
    "volume": "LONG",
    "note": "STRING",
    "trade_day": "DATE",
}
DIGEST = {
    "rows": "5",
    "keys": "5",
    "nulls": "0",
    "watermark": "1767346261000",
    "checksum": "a" * 32,
}


class ScriptedClient:
    """Answers each script the source sends, and records what it was asked."""

    def __init__(
        self,
        *,
        columns: Mapping[str, str] | None = None,
        digest: Mapping[str, str] | None = None,
        days: tuple[str, ...] = ("2026-01-02", "2026-01-05"),
        frame: object = "frame",
    ) -> None:
        self.columns = dict(COLUMNS if columns is None else columns)
        self._digest = dict(DIGEST if digest is None else digest)
        self._days = list(days)
        self._frame = frame
        self.calls: list[tuple[str, Mapping[str, object] | None]] = []

    def run_inline(
        self,
        script: str,
        params: Mapping[str, object] | None = None,
        *,
        data: object | None = None,
    ) -> object:
        self.calls.append((script, params))
        if script == "version()":
            return "3.00.6 2025.11.20"
        if "schema(t).colDefs" in script:
            return self.columns
        if "exec distinct temporalFormat" in script:
            return self._days
        if "dict(`rows`keys`nulls`watermark`checksum" in script:
            return self._digest
        return self._frame


def _source(client: ScriptedClient) -> DolphinDbArchiveSource:
    """Return the source bound to the scripted client's table."""
    return DolphinDbArchiveSource(client, database="dfs://warehouse", table="bars")


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ("column", "script"),
    [
        (ArchiveColumn("s", "string"), 'string(strlen(string(x))) + ":" + string(x)'),
        (ArchiveColumn("i", "integer"), "string(x)"),
        (ArchiveColumn("d", "double", scale=3), "string(long(round(x * 1000)))"),
        (ArchiveColumn("t", "timestamp", unit="ms"), "string(long(x))"),
        (ArchiveColumn("dd", "date"), "string(int(x))"),
    ],
)
def test_each_kind_renders_its_rule_in_dolphindb(column: ArchiveColumn, script: str) -> None:
    assert dolphindb_value_script(column, "x") == script


def test_the_engine_and_version_are_reported() -> None:
    assert _source(ScriptedClient()).describe() == {"engine": "dolphindb", "version": "3.00.6"}


def test_only_closed_partitions_are_listed() -> None:
    client = ScriptedClient()

    days = _source(client).partitions(BARS, date(2026, 1, 5))

    assert [day.isoformat() for day in days] == ["2026-01-02", "2026-01-05"]
    script, params = next(
        call for call in client.calls if "exec distinct temporalFormat" in call[0]
    )
    assert 'dt <= temporalParse(params["through"], "yyyy-MM-dd")' in script
    assert params == {"database": "dfs://warehouse", "table": "bars", "through": "2026-01-05"}


def test_the_digest_is_computed_on_the_server() -> None:
    client = ScriptedClient()

    digest = _source(client).digest(BARS, date(2026, 1, 2))

    assert (digest.rows, digest.watermark, digest.checksum) == (5, "1767346261000", "a" * 32)
    script, params = next(call for call in client.calls if "m = select " in call[0])
    assert 'md5(concat(m.c, "\\n"))' in script
    assert "order by instrument, ts" in script
    assert "group by instrument, ts" in script
    assert params == {"database": "dfs://warehouse", "table": "bars", "day": "2026-01-02"}


def test_a_duplicate_order_key_is_refused() -> None:
    client = ScriptedClient(digest={**DIGEST, "keys": "4"})

    with pytest.raises(ArchiveError, match=r"the order \('instrument', 'ts'\) is not a key"):
        _source(client).digest(BARS, date(2026, 1, 2))


def test_a_null_in_an_order_column_is_refused() -> None:
    client = ScriptedClient(digest={**DIGEST, "nulls": "2"})

    with pytest.raises(ArchiveError, match="2 rows hold a null"):
        _source(client).digest(BARS, date(2026, 1, 2))


def test_a_table_that_does_not_match_the_declaration_is_refused() -> None:
    client = ScriptedClient(columns={**COLUMNS, "close": "FLOAT", "volume": "DOUBLE"})

    with pytest.raises(ArchiveError, match="close is FLOAT, not one of") as raised:
        _source(client).digest(BARS, date(2026, 1, 2))

    assert "volume is DOUBLE, not one of" in str(raised.value)


def test_a_partition_column_that_is_not_a_date_is_refused() -> None:
    client = ScriptedClient(columns={**COLUMNS, "dt": "VARCHAR"})

    with pytest.raises(ArchiveError, match="dt is VARCHAR"):
        _source(client).partitions(BARS, date(2026, 1, 2))


def test_a_microsecond_timestamp_has_nothing_to_match() -> None:
    dataset = ArchiveDataset(
        name="micro",
        partition_column="dt",
        columns=(
            ArchiveColumn("instrument", "string"),
            ArchiveColumn("ts", "timestamp", unit="us"),
        ),
        order=("instrument", "ts"),
        watermark="ts",
    )
    client = ScriptedClient()

    with pytest.raises(ArchiveError, match="ts is TIMESTAMP, not one of"):
        _source(client).digest(dataset, date(2026, 1, 2))


def test_the_table_types_are_checked_once_per_declaration() -> None:
    client = ScriptedClient()
    source = _source(client)

    source.partitions(BARS, date(2026, 1, 5))
    source.digest(BARS, date(2026, 1, 2))

    assert sum("schema(t).colDefs" in script for script, _ in client.calls) == 1


class FakeArrowError(Exception):
    """Stands in for pyarrow's conversion errors."""


class FakeConvertedTable:
    def __init__(self, frame: object, schema: object) -> None:
        self.frame = frame
        self.schema = schema
        self.metadata: object = "pandas"

    def replace_schema_metadata(self, metadata: object) -> FakeConvertedTable:
        self.metadata = metadata
        return self


class FakeTableType:
    @staticmethod
    def from_pandas(frame: object, *, schema: object, preserve_index: bool) -> FakeConvertedTable:
        assert preserve_index is False
        if frame == "lossy":
            raise FakeArrowError("float 1.5 cannot become int64")
        return FakeConvertedTable(frame, schema)


class FakeArrow:
    ArrowInvalid = FakeArrowError
    ArrowTypeError = TypeError
    Table = FakeTableType

    def __getattr__(self, name: str) -> object:
        return lambda *_arguments: name

    def schema(self, fields: object) -> object:
        return ("schema", tuple(fields))  # type: ignore[arg-type]


class FakeOptional:
    def require(self, _feature: str = "") -> object:
        return FakeArrow()


def test_fetched_rows_take_the_declared_schema_without_pandas_metadata(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(archive_module, "_PYARROW", FakeOptional())
    monkeypatch.setattr(dataset_module, "_PYARROW", FakeOptional())
    client = ScriptedClient(frame="rows")

    table = _source(client).fetch(BARS, date(2026, 1, 2))

    assert isinstance(table, FakeConvertedTable)
    assert (table.frame, table.metadata) == ("rows", None)
    assert table.schema == BARS.arrow_schema()
    script, params = client.calls[-1]
    assert script.endswith(
        "select instrument, ts, close, volume, note, trade_day from t"
        ' where dt = temporalParse(params["day"], "yyyy-MM-dd")'
    )
    assert params == {"database": "dfs://warehouse", "table": "bars", "day": "2026-01-02"}


def test_rows_that_do_not_fit_the_declared_schema_are_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(archive_module, "_PYARROW", FakeOptional())
    monkeypatch.setattr(dataset_module, "_PYARROW", FakeOptional())

    with pytest.raises(ArchiveError, match="do not fit the declared schema: float 1.5"):
        _source(ScriptedClient(frame="lossy")).fetch(BARS, date(2026, 1, 2))

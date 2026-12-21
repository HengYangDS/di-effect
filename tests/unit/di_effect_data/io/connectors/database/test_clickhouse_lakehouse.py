"""Tests for the ClickHouse warm-back holder, over a recorded HTTP transport and fake pyarrow."""

# ============================================================================
# Imports
# ============================================================================

import base64
from datetime import date
from typing import Self
from urllib.parse import parse_qs
from urllib.parse import urlsplit

import pytest

import di_effect_data.io.connectors.database.clickhouse.lakehouse as lakehouse_module
from di_effect_adapters.network.http import HttpStatusError
from di_effect_data.io.connectors.database.clickhouse.lakehouse import ClickHouseWarmBackTarget
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from tests._lakehouse import BARS

# ============================================================================
# Test Data
# ============================================================================

LEDGER_DDL = (
    "CREATE TABLE IF NOT EXISTS lake_warmback_marks (dataset String, day Date, revision UInt64,"
    " high_water_mark String, fingerprint String)"
    " ENGINE = ReplacingMergeTree(revision) ORDER BY (dataset, day)"
)
WHERE = " WHERE \"dt\" = toDate('2026-01-02')"
COLUMNS = '"symbol", "ts", "price", "ratio", "volume", "note", "flagged", "trade_day", "dt"'


class Recorder:
    """Stands in for ``send_http_request``: records each call and returns queued bodies."""

    def __init__(self, *bodies: bytes) -> None:
        self.bodies = list(bodies)
        self.calls: list[tuple[str, str, dict[str, str], bytes | None, float | None]] = []

    def __call__(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        body: bytes | None = None,
        timeout: float | None = None,
    ) -> bytes:
        self.calls.append((method, url, dict(headers or {}), body, timeout))
        return self.bodies.pop(0) if self.bodies else b""

    def queries(self) -> list[str]:
        """Return the SQL each recorded request carried."""
        return [parse_qs(urlsplit(url).query)["query"][0] for _, url, _, _, _ in self.calls]


def _target(
    *,
    url: str = "http://host:8123",
    table: str = "bars",
    ledger: str = "lake_warmback_marks",
    timeout: float | None = None,
) -> ClickHouseWarmBackTarget:
    """Return the holder bound to one server, user and table."""
    return ClickHouseWarmBackTarget(
        url=url,
        username="user",
        password="pass",
        table=table,
        ledger=ledger,
        timeout=timeout,
    )


class FakeSink:
    """Collects the bytes an Arrow stream writer produces."""

    def __init__(self) -> None:
        self.written = b""

    def getvalue(self) -> FakeSink:
        return self

    def to_pybytes(self) -> bytes:
        return self.written


class FakeWriter:
    """Writes a table's payload into the sink."""

    def __init__(self, sink: FakeSink) -> None:
        self._sink = sink

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False

    def write_table(self, table: FakeTable) -> None:
        self._sink.written += b"stream:" + table.payload


class FakeIpc:
    """Stands in for ``pyarrow.ipc``."""

    @staticmethod
    def new_stream(sink: FakeSink, schema: object) -> FakeWriter:
        assert schema == "schema"
        return FakeWriter(sink)

    @staticmethod
    def open_stream(reader: FakeReader) -> FakeReader:
        return reader


class FakeReader:
    """Stands in for ``pyarrow.BufferReader`` and the stream it opens."""

    def __init__(self, body: bytes) -> None:
        self.body = body

    def read_all(self) -> tuple[str, bytes]:
        return ("table", self.body)


class FakePyArrow:
    """Stands in for the pyarrow module used by the Arrow-through-DuckDB bridge."""

    ipc = FakeIpc

    def BufferOutputStream(self) -> FakeSink:  # noqa: N802 - pyarrow's name
        return FakeSink()

    def BufferReader(self, body: bytes) -> FakeReader:  # noqa: N802 - pyarrow's name
        return FakeReader(body)


class FakeOptional:
    """Stands in for an optional dependency whose module is present."""

    def __init__(self, module: object) -> None:
        self._module = module

    def require(self, _feature: str = "") -> object:
        return self._module


class FakeTable:
    """An Arrow table as ``to_arrow_table`` returns it."""

    def __init__(self, payload: bytes = b"rows") -> None:
        self.schema: object = "schema"
        self.payload = payload


class FakeRows:
    """A row holder that converts itself to one Arrow table."""

    def __init__(self, table: FakeTable | None = None) -> None:
        self.table = FakeTable() if table is None else table

    def to_arrow_table(self) -> FakeTable:
        return self.table


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize("url", ["ftp://host:8123", "host:8123", "", None])
def test_the_holder_refuses_a_url_that_is_not_http(url: object) -> None:
    with pytest.raises(ValueError, match="url must be an http or https base URL"):
        ClickHouseWarmBackTarget(
            url=url,  # type: ignore[arg-type]
            username="user",
            password="pass",
            table="bars",
        )


@pytest.mark.parametrize(("field", "value"), [("table", "bad-name"), ("ledger", "1marks")])
def test_the_holder_refuses_an_identifier_that_is_not_plain(field: str, value: str) -> None:
    arguments = {"url": "http://host:8123", "username": "user", "password": "pass", "table": "bars"}
    arguments[field] = value

    with pytest.raises(ValueError, match=f"{field} must be a plain identifier"):
        ClickHouseWarmBackTarget(**arguments)


def test_a_request_posts_the_statement_with_basic_auth(monkeypatch: pytest.MonkeyPatch) -> None:
    recorder = Recorder()
    monkeypatch.setattr(lakehouse_module, "send_http_request", recorder)

    _target(timeout=5.0).loaded(BARS, date(2026, 1, 2))

    method, url, headers, body, timeout = recorder.calls[0]
    token = base64.b64encode(b"user:pass").decode("ascii")
    assert (method, timeout, body) == ("POST", 5.0, None)
    assert headers == {"Authorization": f"Basic {token}"}
    parsed = urlsplit(url)
    assert (parsed.scheme, parsed.netloc, parsed.path) == ("http", "host:8123", "/")


def test_a_trailing_slash_of_the_base_url_is_dropped(monkeypatch: pytest.MonkeyPatch) -> None:
    recorder = Recorder()
    monkeypatch.setattr(lakehouse_module, "send_http_request", recorder)

    _target(url="https://host:8443/").loaded(BARS, date(2026, 1, 2))

    assert recorder.calls[0][1].startswith("https://host:8443/?query=")


def test_the_ledger_is_created_once_per_target(monkeypatch: pytest.MonkeyPatch) -> None:
    recorder = Recorder()
    monkeypatch.setattr(lakehouse_module, "send_http_request", recorder)
    target = _target()

    target.loaded(BARS, date(2026, 1, 2))
    target.loaded(BARS, date(2026, 1, 2))
    target.record(BARS, date(2026, 1, 2), high_water_mark="1", fingerprint="f")

    assert recorder.queries()[0] == LEDGER_DDL
    assert recorder.queries().count(LEDGER_DDL) == 1
    assert len(recorder.calls) == 4


def test_loaded_reads_the_mark_and_fingerprint_of_the_day(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder(b"", b'{"high_water_mark":"1767346261000","fingerprint":"abc123"}\n')
    monkeypatch.setattr(lakehouse_module, "send_http_request", recorder)

    recorded = _target().loaded(BARS, date(2026, 1, 2))

    assert recorded == ("1767346261000", "abc123")
    assert recorder.queries()[1] == (
        "SELECT high_water_mark, fingerprint FROM lake_warmback_marks FINAL"
        " WHERE dataset = 'curated.bars' AND day = toDate('2026-01-02') FORMAT JSONEachRow"
    )


def test_loaded_returns_none_when_the_ledger_holds_no_mark(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder(b"", b"\n")
    monkeypatch.setattr(lakehouse_module, "send_http_request", recorder)

    assert _target().loaded(BARS, date(2026, 1, 2)) is None


def test_a_custom_ledger_name_is_used(monkeypatch: pytest.MonkeyPatch) -> None:
    recorder = Recorder()
    monkeypatch.setattr(lakehouse_module, "send_http_request", recorder)

    _target(ledger="marks").loaded(BARS, date(2026, 1, 2))

    assert recorder.queries()[0] == LEDGER_DDL.replace("lake_warmback_marks", "marks")
    assert "FROM marks FINAL" in recorder.queries()[1]


def test_load_replaces_the_day_and_reads_it_back(monkeypatch: pytest.MonkeyPatch) -> None:
    recorder = Recorder(b"", b"", b"", b"server-arrow-stream")
    monkeypatch.setattr(lakehouse_module, "send_http_request", recorder)
    monkeypatch.setattr(lakehouse_module, "_PYARROW", FakeOptional(FakePyArrow()))

    result = _target().load(BARS, date(2026, 1, 2), FakeRows(FakeTable(b"rows")))

    assert result == ("table", b"server-arrow-stream")
    assert recorder.queries() == [
        LEDGER_DDL,
        f"ALTER TABLE bars DELETE{WHERE} SETTINGS mutations_sync = 2",
        "INSERT INTO bars FORMAT ArrowStream",
        f"SELECT {COLUMNS} FROM bars{WHERE} FORMAT ArrowStream",
    ]
    _, _, insert_headers, insert_body, _ = recorder.calls[2]
    token = base64.b64encode(b"user:pass").decode("ascii")
    assert insert_headers == {
        "Authorization": f"Basic {token}",
        "Content-Type": "application/vnd.apache.arrow.stream",
    }
    assert insert_body == b"stream:rows"
    assert "Content-Type" not in recorder.calls[3][2]


def test_a_failed_conversion_sends_no_delete(monkeypatch: pytest.MonkeyPatch) -> None:
    recorder = Recorder()
    monkeypatch.setattr(lakehouse_module, "send_http_request", recorder)
    monkeypatch.setattr(lakehouse_module, "_PYARROW", FakeOptional(FakePyArrow()))

    class RaisingRows:
        def to_arrow_table(self) -> object:
            raise RuntimeError("arrow conversion failed")

    with pytest.raises(RuntimeError, match="arrow conversion failed"):
        _target().load(BARS, date(2026, 1, 2), RaisingRows())

    assert recorder.queries() == [LEDGER_DDL]


def test_the_insert_body_is_an_arrow_stream_serialized_by_pyarrow(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder(b"", b"", b"")
    monkeypatch.setattr(lakehouse_module, "send_http_request", recorder)
    monkeypatch.setattr(lakehouse_module, "_PYARROW", FakeOptional(FakePyArrow()))

    _target().load(BARS, date(2026, 1, 2), FakeRows(FakeTable(b"payload")))

    assert recorder.calls[2][3] == b"stream:payload"


def test_record_appends_the_next_revision_with_escaped_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder()
    monkeypatch.setattr(lakehouse_module, "send_http_request", recorder)

    _target().record(
        BARS,
        date(2026, 1, 2),
        high_water_mark="a'b\\c",
        fingerprint="abc123",
    )

    assert recorder.queries()[1] == (
        "INSERT INTO lake_warmback_marks (dataset, day, revision, high_water_mark, fingerprint)"
        " SELECT 'curated.bars', toDate('2026-01-02'), coalesce(max(revision), 0) + 1,"
        " 'a\\'b\\\\c', 'abc123'"
        " FROM lake_warmback_marks FINAL WHERE dataset = 'curated.bars'"
        " AND day = toDate('2026-01-02')"
    )


def test_an_http_error_status_becomes_a_lake_error(monkeypatch: pytest.MonkeyPatch) -> None:
    closed: list[int] = []

    class ClosedError(HttpStatusError):
        def close(self) -> None:
            closed.append(self.status_code)

    def refuse(*_args: object, **_kwargs: object) -> bytes:
        raise ClosedError(503)

    monkeypatch.setattr(lakehouse_module, "send_http_request", refuse)

    with pytest.raises(
        LakeError, match="clickhouse refused a lakehouse request: http status 503"
    ) as raised:
        _target().loaded(BARS, date(2026, 1, 2))

    assert closed == [503]
    assert raised.value.__cause__ is None

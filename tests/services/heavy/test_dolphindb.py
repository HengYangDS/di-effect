"""Service tests of the DolphinDB adapter and connectors against a real server."""

# ============================================================================
# Imports
# ============================================================================

import uuid
from collections.abc import Iterator
from collections.abc import Mapping
from pathlib import Path

import pytest

from di_effect_adapters.database.dolphindb.script import run_dolphindb_script
from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session
from di_effect_adapters.database.dolphindb.sessions.wrapper import DolphinDbSession
from di_effect_data.io.connectors.database.dolphindb.source import read_dolphindb_source
from di_effect_data.io.connectors.registration.database.dolphindb.sink import (
    build_dolphindb_sink_handler,
)
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_DDB
from di_effect_data.metadata.keys.resource import RESOURCE_URI

# ============================================================================
# Types and Constants
# ============================================================================

_READ_TABLE = "res://di-effect/examples/ddb/examples/io/read-table@v1"
_APPEND_ROWS = "res://di-effect/examples/ddb/examples/io/append-rows@v1"

# ============================================================================
# Private Helpers
# ============================================================================


def _endpoint(env: Mapping[str, str]) -> str:
    return f"127.0.0.1:{env['DI_EFFECT_IT_DOLPHINDB_PORT']}"


def _connect(env: Mapping[str, str]) -> object:
    """Connect to the stack's DolphinDB as the administrator its image ships."""
    return create_dolphindb_session(
        _endpoint(env),
        user=env["DI_EFFECT_IT_DOLPHINDB_USER"],
        password=env["DI_EFFECT_IT_DOLPHINDB_PASSWORD"],
    )


def _script(tmp_path: Path, text: str) -> str:
    path = tmp_path / "script.dos"
    path.write_text(text, encoding="utf-8")
    return str(path)


@pytest.fixture
def session(integration_stack: Mapping[str, str]) -> Iterator[DolphinDbSession]:
    """Yield an adapter session on one connection, closed after the test."""
    client = DolphinDbSession(_endpoint(integration_stack), session=_connect(integration_stack))
    try:
        yield client
    finally:
        client.session.close()


@pytest.fixture
def shared_table(session: DolphinDbSession) -> Iterator[str]:
    """Yield the name of an empty shared table `(id LONG, note STRING)`, dropped after the test."""
    name = f"orders_{uuid.uuid4().hex}"
    session.session.run(f"share table(1:0, `id`note, [LONG, STRING]) as {name}")
    try:
        yield name
    finally:
        session.session.run(f"undef(`{name}, SHARED)")


# ============================================================================
# Tests
# ============================================================================


def test_dolphindb_round_trip(integration_stack: Mapping[str, str]) -> None:
    table = f"round_trip_{uuid.uuid4().hex}"

    writer = _connect(integration_stack)
    try:
        writer.run(f"share table(1:0, `id`note, [INT, STRING]) as {table}")
        writer.run(f"insert into {table} values (7, `written)")
    finally:
        writer.close()

    reader = _connect(integration_stack)
    try:
        rows = reader.run(f"select id, note from {table}").to_dict("records")
        reader.run(f"undef(`{table}, SHARED)")
    finally:
        reader.close()

    assert rows == [{"id": 7, "note": "written"}]


def test_a_script_without_a_result_succeeds(session: DolphinDbSession, tmp_path: Path) -> None:
    assert run_dolphindb_script(session.session, _script(tmp_path, "x = 1")) is None


def test_a_script_reads_its_parameters_by_name(session: DolphinDbSession, tmp_path: Path) -> None:
    path = _script(tmp_path, 'params["ddb.target.table"] + "/" + string(params["buckets"])')

    # `merge_ddb_params` copies a key that metadata holds as None, so the upload must carry one.
    params = {"ddb.target.table": "orders", "buckets": 4, "ddb.table.options": None}

    result = session.run_script(path, params)

    assert result == "orders/4"
    assert not session.session.run('defined("params")')


def test_the_source_reads_the_table_its_parameters_name(
    session: DolphinDbSession, shared_table: str
) -> None:
    session.session.run(f"insert into {shared_table} values (1 2, `a`b)")
    metadata = {
        RESOURCE_URI: _READ_TABLE,
        RESOURCE_TYPE: RESOURCE_TYPE_DDB,
        DDB_TARGET_TABLE: shared_table,
    }

    rows = read_dolphindb_source(metadata, client=session)

    assert rows.to_dict("records") == [{"id": 1, "note": "a"}, {"id": 2, "note": "b"}]


def test_the_sink_appends_its_rows_through_a_session(
    session: DolphinDbSession, shared_table: str
) -> None:
    write = build_dolphindb_sink_handler(client=session)
    metadata = {
        RESOURCE_URI: _APPEND_ROWS,
        RESOURCE_TYPE: RESOURCE_TYPE_DDB,
        DDB_TARGET_TABLE: shared_table,
    }

    write(metadata, [{"id": 1, "note": "a"}, {"id": 2, "note": "b"}])

    rows = session.session.run(f"select id, note from {shared_table}").to_dict("records")
    assert rows == [{"id": 1, "note": "a"}, {"id": 2, "note": "b"}]
    assert not session.session.run('defined("data")')

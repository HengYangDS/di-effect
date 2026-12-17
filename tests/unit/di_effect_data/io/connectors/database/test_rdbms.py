"""Tests for RDBMS IO connectors."""

# ============================================================================
# Imports
# ============================================================================

import re
import tempfile
from contextlib import contextmanager
from pathlib import Path

import pytest

from di_effect_adapters.database.sql.builders.clauses import append_where_clause
from di_effect_adapters.database.sql.builders.clauses import build_where_comparison
from di_effect_adapters.database.sql.builders.statements import build_create_table_sql
from di_effect_adapters.database.sql.builders.statements import build_delete_all_sql
from di_effect_adapters.database.sql.builders.statements import build_insert_sql
from di_effect_adapters.database.sql.builders.statements import build_select_literal_sql
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_adapters.database.sql.keys import SQL_MODE
from di_effect_adapters.database.sql.keys import SQL_PARAMS
from di_effect_data.io.connectors.database.rdbms.sink import write_rdbms_sink
from di_effect_data.io.connectors.database.rdbms.source import read_rdbms_source
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_URI

# ============================================================================
# Tests
# ============================================================================


def test_read_rdbms_source_sql_file() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "orders.db"
        sql_path = Path(tmpdir) / "orders.sql"
        import sqlite3

        conn = sqlite3.connect(str(db_path))
        cursor = None
        try:
            cursor = conn.cursor()
            columns = [("order_id", "INTEGER"), ("amount", "REAL")]
            cursor.execute(build_create_table_sql("orders", columns))
            cursor.executemany(
                build_insert_sql(
                    "orders",
                    [column for column, _ in columns],
                    placeholder_style="qmark",
                ),
                [(1, 10.0), (2, 12.5)],
            )
            conn.commit()
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()
        sql_path.write_text(
            append_where_clause(
                build_select_sql("orders", ["*"]),
                [build_where_comparison("order_id", ">", placeholder=":min_id")],
            ),
            encoding="utf-8",
        )

        rows = read_rdbms_source(
            {
                "source.type": "rdbms",
                "source.params": {"database": str(db_path)},
                RESOURCE_URI: str(sql_path),
                RESOURCE_TYPE: "sql",
                SQL_PARAMS: {"min_id": 1},
            }
        )
    assert len(rows) == 1
    assert rows[0]["order_id"] == 2


def test_read_rdbms_source_requires_table_or_sql() -> None:
    pattern = re.escape(f"source.table or {RESOURCE_URI}")
    with pytest.raises(ValueError, match=pattern):
        read_rdbms_source({"source.type": "rdbms", "source.params": {"database": ":memory:"}})


def test_read_rdbms_source_sqlite_fallback_requires_database() -> None:
    pattern = re.escape("source.params.database is required for sqlite fallback")
    with pytest.raises(ValueError, match=pattern):
        read_rdbms_source({"source.type": "rdbms", "source.table": "orders"})


def test_write_rdbms_sink_sqlite_fallback_requires_database() -> None:
    pattern = re.escape("sink.database is required for sqlite fallback")
    with pytest.raises(ValueError, match=pattern):
        write_rdbms_sink({"sink.table": "orders"}, [{"order_id": 1}])


def test_write_rdbms_sink_rejects_invalid_table() -> None:
    with pytest.raises(ValueError, match="sink.table"):
        write_rdbms_sink({"sink.table": "bad-table"}, [{"order_id": 1}])


def test_write_rdbms_sink_rejects_invalid_columns() -> None:
    with pytest.raises(ValueError, match="sink.columns"):
        write_rdbms_sink(
            {
                "sink.table": "orders",
                "sink.database": ":memory:",
            },
            [{"bad-column": 1}],
        )


def test_read_rdbms_source_uses_fetch_sql() -> None:
    class _Row:
        def __init__(self, payload: object) -> None:
            self._mapping = payload

    class _Executor:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, object]]] = []

        def fetch_sql(self, sql: str, params: object) -> object:
            self.calls.append((sql, dict(params)))
            return [_Row({"order_id": 1})]

    executor = _Executor()
    rows = read_rdbms_source(
        {
            "source.type": "rdbms",
            "source.table": "orders",
        },
        executor=executor,
    )
    assert rows == [{"order_id": 1}]
    assert executor.calls[0][0] == build_select_sql("orders", ["*"], quote_identifiers=True)


def test_read_rdbms_source_uses_execute_sql() -> None:
    class _Executor:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, object]]] = []

        def execute_sql(self, sql: str, params: object) -> object:
            self.calls.append((sql, dict(params)))
            return [{"order_id": 2}]

    executor = _Executor()
    rows = read_rdbms_source(
        {
            "source.type": "rdbms",
            "source.table": "orders",
        },
        executor=executor,
    )
    assert rows == [{"order_id": 2}]


def test_read_rdbms_source_with_resource_uri_executor(tmp_path: Path) -> None:
    sql_path = tmp_path / "orders.sql"
    sql_path.write_text(build_select_literal_sql("1", alias="order_id"), encoding="utf-8")

    class _Executor:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, object]]] = []

        def execute_path(self, path: str, params: object) -> object:
            self.calls.append((path, dict(params)))
            return 1

        def fetch_path(self, path: str, params: object) -> object:
            self.calls.append((path, dict(params)))
            return [{"order_id": 1}]

    executor = _Executor()
    result = read_rdbms_source(
        {
            "source.type": "rdbms",
            RESOURCE_URI: str(sql_path),
            RESOURCE_TYPE: "sql",
            SQL_MODE: "execute",
        },
        executor=executor,
    )
    assert result == 1
    assert executor.calls


def test_write_rdbms_sink_executor_inserts_rows() -> None:
    class _Executor:
        def __init__(self) -> None:
            self.calls: list[tuple[str, object]] = []

        def execute_sql(self, sql: str, params: object = None) -> None:
            self.calls.append((sql, params))

    executor = _Executor()
    rows = [{"order_id": 1, "amount": 10.0}]
    written = write_rdbms_sink(
        {
            "sink.type": "rdbms",
            "sink.table": "orders",
            "sink.mode": "overwrite",
        },
        rows,
        executor=executor,
    )
    assert written == 1
    expected_delete = build_delete_all_sql("orders", quote_identifiers=True)
    expected_insert = build_insert_sql(
        "orders",
        list(rows[0]),
        placeholder_style="named",
        quote_identifiers=True,
    )
    assert any(call[0] == expected_delete for call in executor.calls)
    assert any(call[0] == expected_insert for call in executor.calls)


def test_read_rdbms_source_normalizes_row_mappings() -> None:
    class _Row:
        def __init__(self, payload: object) -> None:
            self._mapping = payload

    class _StubExecutor:
        def fetch_sql(self, _sql: str, _params: object) -> object:
            return [_Row({"a": 1}), {"b": 2}, 3]

    rows = read_rdbms_source({"source.table": "orders"}, executor=_StubExecutor())
    assert rows == [{"a": 1}, {"b": 2}, 3]


def test_write_rdbms_sink_empty_overwrite_emits_no_sql() -> None:
    class _Executor:
        def __init__(self) -> None:
            self.calls: list[tuple[str, object]] = []

        def execute_sql(self, sql: str, params: object = None) -> None:
            self.calls.append((sql, params))

    executor = _Executor()
    written = write_rdbms_sink(
        {"sink.type": "rdbms", "sink.table": "orders", "sink.mode": "overwrite"},
        [],
        executor=executor,
    )

    assert written == 0
    assert executor.calls == []


def test_write_rdbms_sink_validates_columns_before_overwrite_delete() -> None:
    class _Executor:
        def __init__(self) -> None:
            self.calls: list[tuple[str, object]] = []

        def execute_sql(self, sql: str, params: object = None) -> None:
            self.calls.append((sql, params))

    executor = _Executor()
    with pytest.raises(ValueError, match="sink.columns"):
        write_rdbms_sink(
            {"sink.type": "rdbms", "sink.table": "orders", "sink.mode": "overwrite"},
            [{"bad-column": 1}],
            executor=executor,
        )

    assert executor.calls == []


def test_write_rdbms_sink_overwrite_runs_in_one_transaction() -> None:
    class _TransactionalExecutor:
        def __init__(self) -> None:
            self.events: list[str] = []

        def execute_sql(self, sql: str, params: object = None) -> None:
            self.events.append(f"execute:{sql}")

        @contextmanager
        def transaction(self) -> object:
            self.events.append("begin")
            try:
                yield self
            except BaseException:
                self.events.append("rollback")
                raise
            self.events.append("commit")

    executor = _TransactionalExecutor()
    written = write_rdbms_sink(
        {"sink.type": "rdbms", "sink.table": "orders", "sink.mode": "overwrite"},
        [{"order_id": 1}],
        executor=executor,
    )

    assert written == 1
    assert executor.events[0] == "begin"
    assert executor.events[-1] == "commit"
    assert [event for event in executor.events if event.startswith("execute:")] == [
        "execute:" + build_delete_all_sql("orders", quote_identifiers=True),
        "execute:"
        + build_insert_sql(
            "orders",
            ["order_id"],
            placeholder_style="named",
            quote_identifiers=True,
        ),
    ]


def test_write_rdbms_sink_overwrite_rolls_back_on_failure() -> None:
    class _FailingExecutor:
        def __init__(self) -> None:
            self.events: list[str] = []

        def execute_sql(self, sql: str, params: object = None) -> None:
            self.events.append(f"execute:{sql}")
            if "INSERT" in sql.upper():
                raise RuntimeError("insert failed")

        @contextmanager
        def transaction(self) -> object:
            self.events.append("begin")
            try:
                yield self
            except BaseException:
                self.events.append("rollback")
                raise
            self.events.append("commit")

    executor = _FailingExecutor()
    with pytest.raises(RuntimeError, match="insert failed"):
        write_rdbms_sink(
            {"sink.type": "rdbms", "sink.table": "orders", "sink.mode": "overwrite"},
            [{"order_id": 1}],
            executor=executor,
        )

    assert executor.events[:2] == [
        "begin",
        "execute:" + build_delete_all_sql("orders", quote_identifiers=True),
    ]
    assert executor.events[-1] == "rollback"
    assert "commit" not in executor.events

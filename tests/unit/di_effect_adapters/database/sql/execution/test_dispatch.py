"""Tests for SQL step dispatch."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_adapters.database.sql.execution.dispatch import run_sql_step

# ============================================================================
# Tests
# ============================================================================


def test_run_sql_step_execute_path() -> None:
    calls = []

    class FakeExecutor:
        def execute_path(self, path: object, params: object) -> str:
            calls.append(("execute", path, params))
            return "ok"

        def fetch_path(self, path: object, params: object) -> str:
            calls.append(("fetch", path, params))
            return "rows"

    result = run_sql_step(
        FakeExecutor(),
        path="query.sql",
        params={"ds": "2026-02-01"},
        mode="execute",
    )

    assert result == "ok"
    assert calls == [("execute", "query.sql", {"ds": "2026-02-01"})]


def test_run_sql_step_fetch_path() -> None:
    calls = []

    class FakeExecutor:
        def execute_path(self, path: object, params: object) -> str:
            calls.append(("execute", path, params))
            return "ok"

        def fetch_path(self, path: object, params: object) -> str:
            calls.append(("fetch", path, params))
            return "rows"

    result = run_sql_step(FakeExecutor(), path="query.sql", params={}, mode="fetch")

    assert result == "rows"
    assert calls == [("fetch", "query.sql", {})]


def test_run_sql_step_resolves_file_uri(tmp_path: Path) -> None:
    calls = []

    class FakeExecutor:
        def execute_path(self, path: object, params: object) -> str:
            calls.append(("execute", path, params))
            return "ok"

        def fetch_path(self, path: object, params: object) -> str:
            calls.append(("fetch", path, params))
            return "rows"

    sql_path = tmp_path / "query.sql"
    sql_path.write_text("select 1", encoding="utf-8")
    result = run_sql_step(FakeExecutor(), path=sql_path.as_uri(), params={}, mode="fetch")

    assert result == "rows"
    assert calls == [("fetch", str(sql_path), {})]


def test_run_sql_step_rejects_invalid_mode() -> None:
    with pytest.raises(ValueError):
        run_sql_step(object(), path="query.sql", params={}, mode="bad")

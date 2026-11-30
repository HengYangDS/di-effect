"""Tests for SQL step dispatch."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_adapters.database.sql.execution.dispatch import run_sql_step
from di_effect_adapters.database.sql.keys import SQL_MODE

# ============================================================================
# Test Data
# ============================================================================

MODE_MESSAGE = f"{SQL_MODE} must be execute or extract"

# ============================================================================
# Fakes
# ============================================================================


class FakeExecutor:
    def __init__(self) -> None:
        self.calls: list[tuple[str, object, object]] = []

    def execute_path(self, path: object, params: object) -> str:
        self.calls.append(("execute_path", path, params))
        return "ok"

    def fetch_path(self, path: object, params: object) -> str:
        self.calls.append(("fetch_path", path, params))
        return "rows"


# ============================================================================
# Tests
# ============================================================================


def test_run_sql_step_execute_path() -> None:
    executor = FakeExecutor()

    result = run_sql_step(
        executor,
        path="query.sql",
        params={"ds": "2026-02-01"},
        mode="execute",
    )

    assert result == "ok"
    assert executor.calls == [("execute_path", "query.sql", {"ds": "2026-02-01"})]


def test_run_sql_step_extract_reads_rows_through_fetch_path() -> None:
    executor = FakeExecutor()

    result = run_sql_step(executor, path="query.sql", params={}, mode="Extract")

    assert result == "rows"
    assert executor.calls == [("fetch_path", "query.sql", {})]


def test_run_sql_step_resolves_file_uri(tmp_path: Path) -> None:
    executor = FakeExecutor()
    sql_path = tmp_path / "query.sql"
    sql_path.write_text("select 1", encoding="utf-8")

    result = run_sql_step(executor, path=sql_path.as_uri(), params={}, mode="extract")

    assert result == "rows"
    assert executor.calls == [("fetch_path", str(sql_path), {})]


@pytest.mark.parametrize("mode", ["fetch", "bad"])
def test_run_sql_step_refuses_other_modes(mode: str) -> None:
    executor = FakeExecutor()

    with pytest.raises(ValueError, match=MODE_MESSAGE):
        run_sql_step(executor, path="query.sql", params={}, mode=mode)

    assert executor.calls == []

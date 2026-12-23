"""Tests for the checked write's comparison, its refusals and the setting it borrows."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.io.storage import ducklake as ducklake_module
from di_effect_data.io.storage.lakehouse import _duckdb as lake_duckdb
from di_effect_data.io.storage.lakehouse import checked_write as checked_write_module
from di_effect_data.io.storage.lakehouse.checked_write import StaleCheckError
from di_effect_data.io.storage.lakehouse.checked_write import run_checked_write
from tests.unit.di_effect_data.io.storage.test_ducklake_storage import OVERTAKEN
from tests.unit.di_effect_data.io.storage.test_ducklake_storage import FakeDuckDB
from tests.unit.di_effect_data.io.storage.test_ducklake_storage import FakeOptional
from tests.unit.di_effect_data.io.storage.test_ducklake_storage import StubCursor
from tests.unit.di_effect_data.io.storage.test_ducklake_storage import TransactionStub

# ============================================================================
# Test Data
# ============================================================================

CLAIMS = "curated.claims"
OFF = "SET SESSION ducklake_max_retry_count = 0"
RESTORED = "RESET SESSION ducklake_max_retry_count"


class LakeStub(TransactionStub):
    """A catalog at snapshot ``now`` that lists some snapshots and reports some changed tables."""

    def __init__(
        self,
        *refusals: Exception,
        now: int = 5,
        listed: int = 3,
        definitions: int = 1,
        changed: tuple[str, ...] = (),
        scope: str = "GLOBAL",
    ) -> None:
        super().__init__(*refusals)
        self._answers: dict[str, list[tuple[object, ...]]] = {
            "SELECT value, scope FROM duckdb_settings()": [("7", scope)],
            "SELECT current_setting('ducklake_retry_wait_ms')": [(100, 1.5)],
            "SELECT id FROM": [(now,)],
            "SELECT count(*), count(DISTINCT schema_version)": [(listed, definitions)],
        }
        self._changed = changed

    def execute(self, statement: str, parameters: list[object] | None = None) -> StubCursor:
        super().execute(statement, parameters)
        for start, rows in self._answers.items():
            if statement.startswith(start):
                return StubCursor(rows=rows)
        return StubCursor(rows=[(1,)] if any(name in statement for name in self._changed) else [])


@pytest.fixture(autouse=True)
def waited(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Stand in for duckdb and the clock, and return the waits asked for."""
    for module in (ducklake_module, lake_duckdb):
        monkeypatch.setattr(module, "_DUCKDB", FakeOptional(True, FakeDuckDB))
    asked: list[float] = []
    monkeypatch.setattr(checked_write_module.time, "sleep", asked.append)
    return asked


# ============================================================================
# Tests
# ============================================================================


def test_unchanged_tables_let_the_write_commit() -> None:
    connection = LakeStub()

    commit = run_checked_write(
        connection,
        lambda _lake: connection.execute("INSERT"),
        tables=[CLAIMS, "curated.verdicts"],
        snapshot=3,
    )

    assert commit.attempts == 1
    # The first transaction only shows that none was open; the setting changes after it.
    assert connection.statements[:2] == ["BEGIN TRANSACTION", "ROLLBACK"]
    assert connection.statements[3:5] == [OFF, "BEGIN TRANSACTION"]
    assert connection.statements[-3:] == ["INSERT", "COMMIT", RESTORED]
    feeds = [text for text in connection.statements if "ducklake_table_changes" in text]
    assert [text.split("ducklake_table_changes")[1] for text in feeds] == [
        "('lake', 'curated', 'claims', 4, 5) LIMIT 1",
        "('lake', 'curated', 'verdicts', 4, 5) LIMIT 1",
    ]


def test_no_commit_since_the_check_reads_no_change_feed() -> None:
    connection = LakeStub(now=3, listed=1)

    run_checked_write(connection, lambda _lake: None, tables=[CLAIMS], snapshot=3)

    assert not any("ducklake_table_changes" in text for text in connection.statements)
    assert "SELECT 1 FROM lake.curated.claims LIMIT 0" in connection.statements


def test_a_changed_table_refuses_the_write_and_restores_the_setting() -> None:
    connection = LakeStub(changed=("'claims'",))

    with pytest.raises(StaleCheckError, match=r"curated\.claims changed .* snapshot 3"):
        run_checked_write(connection, _never, tables=[CLAIMS], snapshot=3)

    assert connection.statements[-2:] == ["ROLLBACK", RESTORED]
    assert connection.statements.count("BEGIN TRANSACTION") == 2


def test_a_connections_own_setting_is_put_back() -> None:
    connection = LakeStub(scope="LOCAL")

    run_checked_write(connection, lambda _lake: None, tables=[CLAIMS], snapshot=3)

    assert connection.statements[-1] == "SET SESSION ducklake_max_retry_count = 7"


@pytest.mark.parametrize(
    ("now", "listed", "definitions", "message"),
    [
        (5, 2, 1, "does not list every snapshot from 3 to 5"),
        (2, 0, 0, "does not list every snapshot from 3 to 2"),
        (5, 3, 2, "definition changed after snapshot 3"),
    ],
)
def test_an_incomparable_history_refuses_the_write(
    now: int, listed: int, definitions: int, message: str
) -> None:
    connection = LakeStub(now=now, listed=listed, definitions=definitions)

    with pytest.raises(StaleCheckError, match=message):
        run_checked_write(connection, _never, tables=[CLAIMS], snapshot=3)


def test_an_overtaken_commit_compares_and_writes_again(waited: list[float]) -> None:
    connection = LakeStub(OVERTAKEN, OVERTAKEN)
    calls: list[int] = []

    commit = run_checked_write(
        connection, lambda _lake: calls.append(1), tables=[CLAIMS], snapshot=3
    )

    assert (len(calls), commit.attempts) == (3, 3)
    assert sum("current_snapshot" in text for text in connection.statements) == 3
    assert waited == pytest.approx([0.0, 0.1, 0.15])


def test_a_write_overtaken_every_time_fails_naming_the_catalog_and_attempts() -> None:
    connection = LakeStub(OVERTAKEN, OVERTAKEN)

    with pytest.raises(ducklake_module.DuckLakeError, match="'warehouse' .* all 2 attempts"):
        run_checked_write(
            connection,
            lambda _lake: None,
            tables=[CLAIMS],
            snapshot=3,
            attempts=2,
            alias="warehouse",
        )

    assert connection.statements[-1] == RESTORED


@pytest.mark.parametrize(
    ("tables", "snapshot", "message"),
    [
        ([], 3, "at least one table"),
        (CLAIMS, 3, "at least one table"),
        (["claims"], 3, r"namespace\.table"),
        (["a.b.c"], 3, r"namespace\.table"),
        (["curated.claims; DROP"], 3, "identifier"),
        ([CLAIMS], -1, "snapshot"),
        ([CLAIMS], True, "snapshot"),
    ],
)
def test_an_unusable_argument_is_refused_before_the_catalog_is_read(
    tables: list[str], snapshot: int, message: str
) -> None:
    connection = LakeStub()

    with pytest.raises(ValueError, match=message):
        run_checked_write(connection, _never, tables=tables, snapshot=snapshot)

    assert connection.statements == []


# ============================================================================
# Private Helpers
# ============================================================================


def _never(_lake: object) -> None:
    raise AssertionError("the work must not run")

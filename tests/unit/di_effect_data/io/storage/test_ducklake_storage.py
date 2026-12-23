"""Tests for the DuckLake helpers of di_effect_data.io.storage."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime

import pytest

import di_effect_data.io.storage.ducklake as ducklake_module

# ============================================================================
# Fakes
# ============================================================================


class FakeError(Exception):
    """Stand-in for duckdb.Error."""


class FakeTransactionError(FakeError):
    """Stand-in for duckdb.TransactionException."""


class FakeDuckDB:
    Error = FakeError
    TransactionException = FakeTransactionError


# The message DuckDB 2.0.1 gave a commit DuckLake refused, measured against a Postgres catalog.
REFUSED = FakeTransactionError(
    "TransactionContext Error: Failed to commit: Failed to commit DuckLake transaction.\n"
    'Transaction conflict - attempting to drop table with index "34" - but another transaction'
    " has dropped it already"
)

# The message it gave a commit another one overtook while ``ducklake_max_retry_count`` was 0.
OVERTAKEN = FakeTransactionError(
    "TransactionContext Error: Failed to commit: Failed to commit DuckLake transaction.\n"
    "Exceeded the maximum retry count of 0 set by the ducklake_max_retry_count setting."
)


class FakeOptional:
    def __init__(self, available: bool, module: object | None = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: str = "") -> object:
        if not self.available:
            raise RuntimeError("missing dependency")
        return self._module


class StubCursor:
    def __init__(self, rows: list[tuple[object, ...]] | None = None, arrow: object = None) -> None:
        self._rows = rows or []
        self._arrow = arrow if arrow is not None else {"arrow": True}
        self.written = 0

    def fetchall(self) -> list[tuple[object, ...]]:
        return self._rows

    def fetchone(self) -> tuple[object, ...]:
        return (self.written,)

    def to_arrow_table(self) -> object:
        return self._arrow


class StubConnection:
    def __init__(self, *, error: Exception | None = None, written: int = 3) -> None:
        self.statements: list[str] = []
        self.parameters: list[list[object] | None] = []
        self.registered: dict[str, object] = {}
        self.released: list[str] = []
        self._error = error
        self._cursor = StubCursor(
            rows=[(0, datetime(2026, 1, 2, 9, 30), 0, {"schemas_created": ["main"]})],
        )
        self._cursor.written = written

    def execute(self, statement: str, parameters: list[object] | None = None) -> StubCursor:
        self.statements.append(statement)
        self.parameters.append(parameters)
        if self._error is not None:
            raise self._error
        return self._cursor

    def register(self, name: str, data: object) -> None:
        self.registered[name] = data

    def unregister(self, name: str) -> None:
        self.released.append(name)
        self.registered.pop(name, None)


class TransactionStub(StubConnection):
    """A connection whose next commits fail with the given errors, and whose rollback may fail."""

    def __init__(self, *refusals: Exception, rollback_error: Exception | None = None) -> None:
        super().__init__()
        self._refusals = list(refusals)
        self._rollback_error = rollback_error

    def execute(self, statement: str, parameters: list[object] | None = None) -> StubCursor:
        cursor = super().execute(statement, parameters)
        if statement == "COMMIT" and self._refusals:
            raise self._refusals.pop(0)
        if statement == "ROLLBACK" and self._rollback_error is not None:
            raise self._rollback_error
        return cursor


class PartitionStub(StubConnection):
    """A connection that counts ``stray`` rows outside the named partitions."""

    def __init__(self, stray: int) -> None:
        super().__init__()
        self._stray = stray

    def execute(self, statement: str, parameters: list[object] | None = None) -> StubCursor:
        cursor = super().execute(statement, parameters)
        if statement.startswith("SELECT count(*)"):
            return StubCursor(rows=[(self._stray,)])
        return cursor


@pytest.fixture
def ducklake(monkeypatch: pytest.MonkeyPatch) -> StubConnection:
    monkeypatch.setattr(ducklake_module, "_DUCKDB", FakeOptional(True, FakeDuckDB))
    return StubConnection()


# ============================================================================
# Tests
# ============================================================================


def test_an_empty_catalog_is_refused(ducklake: StubConnection) -> None:
    with pytest.raises(ValueError, match="catalog"):
        ducklake_module.attach_ducklake(ducklake, catalog="", data_path="/data")


def test_an_empty_data_path_is_refused(ducklake: StubConnection) -> None:
    with pytest.raises(ValueError, match="data_path"):
        ducklake_module.attach_ducklake(
            ducklake, catalog="ducklake:postgres:dbname=l", data_path=" "
        )


def test_an_alias_that_is_not_an_identifier_is_refused(ducklake: StubConnection) -> None:
    with pytest.raises(ValueError, match="alias"):
        ducklake_module.attach_ducklake(
            ducklake,
            catalog="ducklake:postgres:dbname=l",
            data_path="/data",
            alias="lake; DROP TABLE x",
        )


def test_attach_loads_the_extension_and_attaches(ducklake: StubConnection) -> None:
    ducklake_module.attach_ducklake(
        ducklake,
        catalog="ducklake:postgres:dbname=l host=h",
        data_path="/data/lake",
        alias="research",
    )

    assert ducklake.statements == [
        "INSTALL ducklake; LOAD ducklake;",
        "ATTACH 'ducklake:postgres:dbname=l host=h' AS research (DATA_PATH '/data/lake')",
    ]


def test_a_quote_in_a_value_is_escaped(ducklake: StubConnection) -> None:
    ducklake_module.attach_ducklake(
        ducklake,
        catalog="ducklake:postgres:password=a'b",
        data_path="/data",
    )

    assert "'ducklake:postgres:password=a''b'" in ducklake.statements[1]


def test_an_engine_error_never_repeats_the_catalog(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ducklake_module, "_DUCKDB", FakeOptional(True, FakeDuckDB))
    secret = "ducklake:postgres:dbname=l password=hunter2"
    connection = StubConnection(error=FakeError(f"failed to attach {secret}"))

    with pytest.raises(ducklake_module.DuckLakeError) as raised:
        ducklake_module.attach_ducklake(connection, catalog=secret, data_path="/data")

    message = str(raised.value)
    assert "hunter2" not in message
    assert secret not in message
    assert "<catalog>" in message


def test_append_issues_one_insert(ducklake: StubConnection) -> None:
    written = ducklake_module.write_ducklake_dataset(ducklake, "factor", {"dt": [date(2026, 1, 2)]})

    assert written == 3
    assert len(ducklake.statements) == 1
    statement = ducklake.statements[0]
    assert statement.startswith("INSERT INTO lake.factor SELECT * FROM _ducklake_source_")
    assert ducklake.registered == {}
    assert len(ducklake.released) == 1


def test_replace_issues_one_statement_that_replaces_the_dataset(ducklake: StubConnection) -> None:
    ducklake_module.write_ducklake_dataset(
        ducklake, "factor", {"dt": [date(2026, 1, 2)]}, mode="replace"
    )

    assert len(ducklake.statements) == 1
    assert ducklake.statements[0].startswith("CREATE OR REPLACE TABLE lake.factor AS SELECT")


def test_an_unknown_mode_is_refused(ducklake: StubConnection) -> None:
    with pytest.raises(ValueError, match="mode"):
        ducklake_module.write_ducklake_dataset(ducklake, "factor", {"dt": []}, mode="upsert")


def test_a_parquet_path_is_read_in_place(ducklake: StubConnection) -> None:
    ducklake_module.write_ducklake_dataset(
        ducklake, "factor", "/export/factor/dt=2026-01-02/*.parquet"
    )

    assert "read_parquet('/export/factor/dt=2026-01-02/*.parquet')" in ducklake.statements[0]
    assert ducklake.registered == {}
    assert ducklake.released == []


@pytest.mark.parametrize(
    "dataset",
    ["bad-name", "lake.research.factor", "lake.bad-name", ".factor", "factor."],
)
def test_a_dataset_that_is_not_a_qualified_identifier_is_refused(
    ducklake: StubConnection,
    dataset: str,
) -> None:
    with pytest.raises(ValueError, match="dataset"):
        ducklake_module.write_ducklake_dataset(ducklake, dataset, {"dt": []})

    assert ducklake.statements == []


def test_a_qualified_replace_creates_the_namespace_and_the_table(ducklake: StubConnection) -> None:
    ducklake_module.write_ducklake_dataset(
        ducklake, "research.factor", {"dt": [date(2026, 1, 2)]}, mode="replace"
    )

    assert len(ducklake.statements) == 2
    assert ducklake.statements[0] == "CREATE SCHEMA IF NOT EXISTS lake.research"
    assert ducklake.statements[1].startswith(
        "CREATE OR REPLACE TABLE lake.research.factor AS SELECT * FROM _ducklake_source_"
    )


def test_an_append_into_a_qualified_table_issues_one_insert(ducklake: StubConnection) -> None:
    ducklake_module.write_ducklake_dataset(ducklake, "raw.ticks", {"dt": []})

    assert len(ducklake.statements) == 1
    assert ducklake.statements[0].startswith(
        "INSERT INTO lake.raw.ticks SELECT * FROM _ducklake_source_"
    )


def test_a_qualified_replace_targets_the_namespace_table() -> None:
    connection = PartitionStub(stray=0)
    days = [date(2026, 1, 2)]

    ducklake_module.replace_ducklake_partitions(
        connection, "research.factor", {"dt": days}, column="dt", values=days
    )

    _count, delete, insert = connection.statements
    assert delete == "DELETE FROM lake.research.factor WHERE dt IN (?)"
    assert insert.startswith("INSERT INTO lake.research.factor SELECT * FROM _ducklake_source_")


def test_a_qualified_read_targets_the_namespace_table(ducklake: StubConnection) -> None:
    ducklake_module.read_ducklake_dataset(ducklake, "research.factor")

    assert ducklake.statements == ["SELECT * FROM lake.research.factor"]


def test_write_never_opens_a_transaction(ducklake: StubConnection) -> None:
    ducklake_module.write_ducklake_dataset(ducklake, "factor", {"dt": []})
    ducklake_module.write_ducklake_dataset(ducklake, "factor", {"dt": []}, mode="replace")

    assert not any(statement.upper().startswith("BEGIN") for statement in ducklake.statements)


def test_read_without_a_pin_reads_the_current_state(ducklake: StubConnection) -> None:
    table = ducklake_module.read_ducklake_dataset(ducklake, "factor")

    assert table == {"arrow": True}
    assert ducklake.statements == ["SELECT * FROM lake.factor"]


def test_read_pins_a_snapshot(ducklake: StubConnection) -> None:
    ducklake_module.read_ducklake_dataset(ducklake, "factor", snapshot=7)

    assert ducklake.statements == ["SELECT * FROM lake.factor AT (VERSION => 7)"]


def test_read_pins_an_instant(ducklake: StubConnection) -> None:
    ducklake_module.read_ducklake_dataset(ducklake, "factor", as_of=datetime(2026, 1, 2, 9, 30, 0))

    assert ducklake.statements == [
        "SELECT * FROM lake.factor AT (TIMESTAMP => TIMESTAMP '2026-01-02 09:30:00')"
    ]


def test_read_refuses_two_pins_at_once(ducklake: StubConnection) -> None:
    with pytest.raises(ValueError, match="not both"):
        ducklake_module.read_ducklake_dataset(ducklake, "factor", snapshot=1, as_of="2026-01-02")


def test_read_refuses_an_unusable_snapshot_identifier(ducklake: StubConnection) -> None:
    with pytest.raises(ValueError, match="snapshot"):
        ducklake_module.read_ducklake_dataset(ducklake, "factor", snapshot=-1)


def test_an_engine_refusal_becomes_a_ducklake_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ducklake_module, "_DUCKDB", FakeOptional(True, FakeDuckDB))
    connection = StubConnection(
        error=FakeError("Invalid Input Error: No snapshot found at version 99")
    )

    with pytest.raises(ducklake_module.DuckLakeError) as raised:
        ducklake_module.read_ducklake_dataset(connection, "factor", snapshot=99)

    message = str(raised.value)
    assert "factor" in message
    assert "No snapshot found at version 99" in message


def test_snapshots_map_rows_to_records(ducklake: StubConnection) -> None:
    snapshots = ducklake_module.list_ducklake_snapshots(ducklake)

    assert snapshots == (
        ducklake_module.DuckLakeSnapshot(
            snapshot_id=0,
            snapshot_time=datetime(2026, 1, 2, 9, 30),
            schema_version=0,
            changes={"schemas_created": ["main"]},
        ),
    )
    assert ducklake.statements[0].startswith("SELECT snapshot_id, snapshot_time, schema_version")
    assert "ORDER BY snapshot_id" in ducklake.statements[0]


def test_a_missing_duckdb_is_reported_as_the_optional_dependency(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ducklake_module, "_DUCKDB", FakeOptional(False))

    with pytest.raises(RuntimeError, match="missing dependency"):
        ducklake_module.read_ducklake_dataset(StubConnection(), "factor")


def test_read_uses_the_relation_path_when_the_connection_offers_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ducklake_module, "_DUCKDB", FakeOptional(True, FakeDuckDB))

    class Relation:
        def to_arrow_table(self) -> object:
            return {"arrow": "relation"}

    class RelationConnection(StubConnection):
        def sql(self, statement: str) -> Relation:
            self.statements.append(statement)
            return Relation()

    connection = RelationConnection()

    table = ducklake_module.read_ducklake_dataset(connection, "factor", snapshot=2)

    assert table == {"arrow": "relation"}
    assert connection.statements == ["SELECT * FROM lake.factor AT (VERSION => 2)"]


def test_a_transaction_commits_its_work_once(ducklake: StubConnection) -> None:
    connection = TransactionStub()

    def work(lake: object) -> str:
        assert lake is connection
        connection.execute("SELECT 1")
        return "derived"

    commit = ducklake_module.run_ducklake_transaction(connection, work)

    assert (commit.value, commit.attempts) == ("derived", 1)
    assert connection.statements == ["BEGIN TRANSACTION", "SELECT 1", "COMMIT"]


@pytest.mark.parametrize("refusal", [REFUSED, OVERTAKEN])
def test_a_commit_refused_for_a_conflict_runs_the_work_again(
    ducklake: StubConnection, refusal: Exception
) -> None:
    connection = TransactionStub(refusal)
    calls: list[int] = []

    commit = ducklake_module.run_ducklake_transaction(connection, lambda _lake: calls.append(1))

    assert (len(calls), commit.attempts) == (2, 2)
    # DuckDB has already ended a transaction whose commit it refused, so nothing is rolled back.
    assert connection.statements == ["BEGIN TRANSACTION", "COMMIT", "BEGIN TRANSACTION", "COMMIT"]


def test_a_failing_work_is_rolled_back_and_not_retried(ducklake: StubConnection) -> None:
    connection = TransactionStub()
    calls: list[int] = []

    def work(_lake: object) -> None:
        calls.append(1)
        raise KeyError("derivation failed")

    with pytest.raises(KeyError, match="derivation failed"):
        ducklake_module.run_ducklake_transaction(connection, work)

    assert calls == [1]
    assert connection.statements == ["BEGIN TRANSACTION", "ROLLBACK"]


def test_a_failed_rollback_keeps_the_work_error(ducklake: StubConnection) -> None:
    connection = TransactionStub(rollback_error=FakeError("no transaction is active"))

    def work(_lake: object) -> None:
        raise KeyError("derivation failed")

    with pytest.raises(KeyError, match="derivation failed"):
        ducklake_module.run_ducklake_transaction(connection, work)


@pytest.mark.parametrize(
    "refusal",
    [
        FakeError("IO Error: could not write the catalog"),
        FakeTransactionError("TransactionContext Error: cannot commit - no transaction is active"),
    ],
)
def test_a_commit_refused_for_another_reason_is_not_retried(
    ducklake: StubConnection,
    refusal: Exception,
) -> None:
    connection = TransactionStub(refusal)

    with pytest.raises(ducklake_module.DuckLakeError, match="failed"):
        ducklake_module.run_ducklake_transaction(connection, lambda _lake: None)

    assert connection.statements == ["BEGIN TRANSACTION", "COMMIT"]


def test_every_commit_refused_fails_naming_the_attempts(ducklake: StubConnection) -> None:
    connection = TransactionStub(REFUSED, REFUSED)

    with pytest.raises(ducklake_module.DuckLakeError, match="all 2 attempts"):
        ducklake_module.run_ducklake_transaction(connection, lambda _lake: None, attempts=2)

    assert connection.statements.count("BEGIN TRANSACTION") == 2


@pytest.mark.parametrize("attempts", [0, -1, True])
def test_attempts_must_be_a_positive_integer(ducklake: StubConnection, attempts: int) -> None:
    with pytest.raises(ValueError, match="attempts"):
        ducklake_module.run_ducklake_transaction(ducklake, lambda _lake: None, attempts=attempts)

    assert ducklake.statements == []


def test_replace_deletes_the_named_partitions_and_appends(ducklake: StubConnection) -> None:
    connection = PartitionStub(stray=0)
    days = [date(2026, 1, 2), date(2026, 1, 5)]

    written = ducklake_module.replace_ducklake_partitions(
        connection, "factor", {"dt": days}, column="dt", values=days
    )

    assert written == 3
    count, delete, insert = connection.statements
    assert count.endswith("WHERE dt IS NULL OR dt NOT IN (?, ?)")
    assert delete == "DELETE FROM lake.factor WHERE dt IN (?, ?)"
    assert insert.startswith("INSERT INTO lake.factor SELECT * FROM _ducklake_source_")
    assert connection.parameters == [days, days, None]
    assert connection.registered == {}
    assert len(connection.released) == 1


def test_replace_refuses_rows_outside_the_named_partitions(ducklake: StubConnection) -> None:
    connection = PartitionStub(stray=2)

    with pytest.raises(ValueError, match="2 rows whose dt"):
        ducklake_module.replace_ducklake_partitions(
            connection, "factor", {"dt": []}, column="dt", values=[date(2026, 1, 2)]
        )

    assert len(connection.statements) == 1
    assert len(connection.released) == 1


@pytest.mark.parametrize(
    ("column", "values", "field"),
    [("dt", [], "values"), ("dt; --", [date(2026, 1, 2)], "column")],
)
def test_replace_refuses_unusable_arguments(
    ducklake: StubConnection,
    column: str,
    values: list[date],
    field: str,
) -> None:
    with pytest.raises(ValueError, match=field):
        ducklake_module.replace_ducklake_partitions(
            ducklake, "factor", {"dt": []}, column=column, values=values
        )

    assert ducklake.statements == []

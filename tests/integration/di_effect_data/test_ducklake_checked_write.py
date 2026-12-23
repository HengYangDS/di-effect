"""Two-process acceptance of the lake write locked to its check's snapshot.

The competing writer is a real operating-system process. It commits after the checked write has
compared its tables and before that write commits, which is the moment DuckLake's own conflict
rules let a stale write through.

They run only when a catalog and a data directory are named in the environment, as in
`test_ducklake_dataset.py`.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
import time
from collections.abc import Callable
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest

# The extra is optional; see `test_ducklake_conflict.py` for why the import is guarded this way.
try:
    import duckdb
except ImportError:  # pragma: no cover - the extra is optional
    duckdb = None

from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.ducklake import list_ducklake_snapshots
from di_effect_data.io.storage.ducklake import run_ducklake_transaction
from di_effect_data.io.storage.lakehouse.checked_write import StaleCheckError
from di_effect_data.io.storage.lakehouse.checked_write import run_checked_write
from di_effect_data.io.storage.lakehouse.dataset import LakeError

# ============================================================================
# Test Data
# ============================================================================

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(duckdb is None, reason="install the duckdb extra to run"),
    pytest.mark.skipif(
        not (
            os.environ.get("DI_EFFECT_DUCKLAKE_CATALOG")
            and os.environ.get("DI_EFFECT_DUCKLAKE_DATA")
        ),
        reason="set DI_EFFECT_DUCKLAKE_CATALOG and DI_EFFECT_DUCKLAKE_DATA to run",
    ),
]

_COMPETITOR = """
import os, sys, time
from di_effect_data.io.storage.ducklake import connect_ducklake

statement, gate = sys.argv[1], sys.argv[2]
connection = connect_ducklake(
    catalog=os.environ["DI_EFFECT_DUCKLAKE_CATALOG"],
    data_path=os.environ["DI_EFFECT_DUCKLAKE_DATA"],
)
open(os.path.join(gate, "ready"), "w").close()
deadline = time.monotonic() + 60
while not os.path.exists(os.path.join(gate, "compared")):
    if time.monotonic() > deadline:
        sys.exit("TIMED-OUT waiting for the checked write")
    time.sleep(0.02)
connection.execute(statement).fetchall()
open(os.path.join(gate, "committed"), "w").close()
"""

CHANGES = {
    "insert": "INSERT INTO {claims} VALUES (99, 9)",
    "delete": "DELETE FROM {claims} WHERE k = 7",
    "update": "UPDATE {claims} SET v = 5 WHERE k = 8",
}

# ============================================================================
# Fixtures
# ============================================================================


class Lake:
    """One connection with claims, verdicts, and a table of the claims' name no check reads."""

    def __init__(self) -> None:
        self.connection = connect_ducklake(
            catalog=os.environ["DI_EFFECT_DUCKLAKE_CATALOG"],
            data_path=os.environ["DI_EFFECT_DUCKLAKE_DATA"],
        )
        mark = uuid4().hex[:10]
        self.claims, self.verdicts = f"research.claims_{mark}", f"curated.verdicts_{mark}"
        self.other = f"curated.claims_{mark}"
        for namespace in ("research", "curated"):
            self.run(f"CREATE SCHEMA IF NOT EXISTS lake.{namespace}")
        for table in (self.claims, self.verdicts, self.other):
            self.run(f"CREATE TABLE lake.{table} (k INTEGER, v INTEGER)")
        for value in (1, 2):
            self.run(f"INSERT INTO lake.{self.claims} SELECT i, {value} FROM range(50) t(i)")

    def run(self, statement: str) -> list[tuple[object, ...]]:
        return self.connection.execute(statement).fetchall()  # type: ignore[attr-defined]

    def snapshot(self) -> int:
        return list_ducklake_snapshots(self.connection)[-1].snapshot_id

    def publish(self, _lake: object) -> None:
        self.run(f"INSERT INTO lake.{self.verdicts} VALUES (1, 1)")

    def retries(self) -> tuple[object, object]:
        [(value, scope)] = self.run(
            "SELECT value, scope FROM duckdb_settings() WHERE name = 'ducklake_max_retry_count'"
        )
        return value, scope

    def published(self) -> int:
        [(rows,)] = self.run(f"SELECT count(*) FROM lake.{self.verdicts}")
        return int(str(rows))

    def checked(self, work: Callable[[object], None], snapshot: int) -> int:
        """Run the checked write on the claims and verdict tables and return its attempts."""
        return run_checked_write(
            self.connection, work, tables=[self.claims, self.verdicts], snapshot=snapshot
        ).attempts


@pytest.fixture
def lake() -> Iterator[Lake]:
    opened = Lake()
    try:
        yield opened
    finally:
        opened.connection.close()  # type: ignore[attr-defined]


# ============================================================================
# Private Helpers
# ============================================================================


def _await(path: Path, process: subprocess.Popen[str]) -> None:
    deadline = time.monotonic() + 60
    while not path.exists():
        if process.poll() not in (None, 0) or time.monotonic() > deadline:
            process.kill()
            raise AssertionError(f"the competing writer failed: {process.communicate()[0]}")
        time.sleep(0.02)


def _overtaken(
    lake: Lake, statement: str, gate: Path, write: Callable[[Callable[[object], None]], int]
) -> tuple[int, Exception | None]:
    """Run ``write`` while another process commits ``statement`` inside its first attempt.

    Returns how often the work ran, and the write's error when it failed.
    """
    process = subprocess.Popen(
        [sys.executable, "-c", _COMPETITOR, statement, str(gate)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    calls: list[int] = []

    def work(connection: object) -> None:
        calls.append(1)
        lake.publish(connection)
        (gate / "compared").touch()
        _await(gate / "committed", process)

    try:
        _await(gate / "ready", process)
        write(work)
    except LakeError as exc:
        return len(calls), exc
    finally:
        process.kill()
        process.communicate()
    return len(calls), None


# ============================================================================
# Tests
# ============================================================================


def test_a_write_on_unchanged_tables_commits(lake: Lake) -> None:
    assert lake.checked(lake.publish, lake.snapshot()) == 1
    assert lake.published() == 1
    assert lake.retries() == ("10", "GLOBAL")


def test_an_open_transaction_is_refused_and_the_setting_kept(lake: Lake) -> None:
    lake.run("BEGIN TRANSACTION")

    with pytest.raises(LakeError, match="transaction within a transaction"):
        lake.checked(lake.publish, 0)

    lake.run("ROLLBACK")
    assert lake.retries() == ("10", "GLOBAL")


@pytest.mark.parametrize("change", CHANGES)
def test_a_change_after_the_check_refuses_the_write(lake: Lake, change: str) -> None:
    snapshot = lake.snapshot()
    lake.run(CHANGES[change].format(claims=f"lake.{lake.claims}"))
    calls: list[int] = []

    with pytest.raises(StaleCheckError, match=f"{lake.claims} changed .* snapshot {snapshot}"):
        lake.checked(lambda _lake: calls.append(1), snapshot)

    assert calls == []
    assert lake.published() == 0


@pytest.mark.parametrize("change", CHANGES)
def test_a_change_while_the_write_is_open_refuses_it(
    lake: Lake, change: str, tmp_path: Path
) -> None:
    snapshot = lake.snapshot()
    statement = CHANGES[change].format(claims=f"lake.{lake.claims}")

    calls, error = _overtaken(lake, statement, tmp_path, lambda work: lake.checked(work, snapshot))

    assert isinstance(error, StaleCheckError)
    assert calls == 1
    assert lake.published() == 0


def test_a_connections_own_retry_value_does_not_open_the_lock(lake: Lake, tmp_path: Path) -> None:
    lake.run("SET SESSION ducklake_max_retry_count = 20")
    snapshot = lake.snapshot()
    statement = CHANGES["insert"].format(claims=f"lake.{lake.claims}")

    _calls, error = _overtaken(lake, statement, tmp_path, lambda work: lake.checked(work, snapshot))

    assert isinstance(error, StaleCheckError)
    assert lake.published() == 0
    assert lake.retries() == ("20", "LOCAL")


def test_without_the_lock_the_same_race_commits_a_stale_write(lake: Lake, tmp_path: Path) -> None:
    statement = CHANGES["insert"].format(claims=f"lake.{lake.claims}")

    calls, error = _overtaken(
        lake,
        statement,
        tmp_path,
        lambda work: run_ducklake_transaction(lake.connection, work).attempts,
    )

    assert (calls, error) == (1, None)
    assert lake.published() == 1


def test_another_tables_commit_costs_one_attempt(lake: Lake, tmp_path: Path) -> None:
    snapshot = lake.snapshot()

    calls, error = _overtaken(
        lake,
        f"INSERT INTO lake.{lake.other} VALUES (1, 1)",
        tmp_path,
        lambda work: lake.checked(work, snapshot),
    )

    assert (calls, error) == (2, None)
    assert lake.published() == 1


@pytest.mark.parametrize(
    "statements",
    [
        ("ALTER TABLE lake.{claims} DROP COLUMN v",),
        ("DROP TABLE lake.{claims}", "CREATE TABLE lake.{claims} (k INTEGER, v INTEGER)"),
        ("ALTER TABLE lake.{claims} RENAME TO {name}_moved",),
    ],
)
def test_a_changed_definition_refuses_the_write(lake: Lake, statements: tuple[str, ...]) -> None:
    snapshot = lake.snapshot()
    for statement in statements:
        lake.run(statement.format(claims=lake.claims, name=lake.claims.split(".")[1]))

    with pytest.raises(StaleCheckError, match="definition changed"):
        lake.checked(lake.publish, snapshot)

    assert lake.published() == 0


def test_an_expired_snapshot_refuses_the_write(lake: Lake) -> None:
    snapshot = lake.snapshot()
    for value in (1, 2):
        lake.run(f"INSERT INTO lake.{lake.other} VALUES ({value}, 1)")
    lake.run(f"CALL ducklake_expire_snapshots('lake', versions => [{snapshot + 1}])")

    with pytest.raises(StaleCheckError, match="does not list every snapshot"):
        lake.checked(lake.publish, snapshot)

    assert lake.published() == 0


def test_merging_files_is_not_a_change(lake: Lake) -> None:
    lake.run(f"INSERT INTO lake.{lake.claims} SELECT i, 3 FROM range(50) t(i)")
    snapshot = lake.snapshot()
    name = lake.claims.split(".")[1]
    lake.run(f"CALL ducklake_merge_adjacent_files('lake', '{name}', schema => 'research')")
    assert lake.snapshot() > snapshot, "the merge must have made a snapshot to be passed over"

    assert lake.checked(lake.publish, snapshot) == 1


def test_a_table_the_catalog_does_not_hold_is_refused(lake: Lake) -> None:
    with pytest.raises(LakeError, match="does not exist"):
        run_checked_write(
            lake.connection, lake.publish, tables=["curated.absent"], snapshot=lake.snapshot()
        )

    assert lake.published() == 0

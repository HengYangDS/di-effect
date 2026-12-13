"""Two-process acceptance of the DuckLake write-conflict obligation.

A single interpreter cannot falsify it: two connections in one process are one scheduler's view.
The children are real operating-system processes; each holds a transaction open with its write
staged and waits until the other has staged too, so the second commit meets a catalog the first has
already moved, whatever the machine's load.

They run only when a catalog and a data directory are named in the environment, as in
`test_ducklake_dataset.py`.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from uuid import uuid4

import pytest

# The extras are optional, so the module imports without them and the marker below skips the
# tests. A module-level `importorskip` would instead record a collection error, whose entry the
# JUnit report and pytest's own event stream name differently.
try:
    import duckdb
    import pyarrow as pa
except ImportError:  # pragma: no cover - the extras are optional
    duckdb = None
    pa = None

import di_effect_data.io.storage.ducklake as ducklake_module

# ============================================================================
# Test Data
# ============================================================================

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        duckdb is None or pa is None,
        reason="install the duckdb and pyarrow extras to run",
    ),
    pytest.mark.skipif(
        not (
            os.environ.get("DI_EFFECT_DUCKLAKE_CATALOG")
            and os.environ.get("DI_EFFECT_DUCKLAKE_DATA")
        ),
        reason="set DI_EFFECT_DUCKLAKE_CATALOG and DI_EFFECT_DUCKLAKE_DATA to run",
    ),
]

_CHILD = """
import os
import sys
import time

import duckdb

role, mode, dataset, gate = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
connection = duckdb.connect()
connection.execute("INSTALL ducklake; LOAD ducklake;")
connection.execute(
    "ATTACH '" + os.environ["CATALOG"] + "' AS lake (DATA_PATH '" + os.environ["DATA"] + "')"
)
try:
    connection.execute("BEGIN TRANSACTION")
    if mode == "update":
        connection.execute(
            "UPDATE lake." + dataset
            + " SET value = CAST(? AS DOUBLE) WHERE dt = DATE '2026-01-02'",
            [role],
        )
    elif mode == "replace":
        day = "2026-04-0" + role
        connection.execute("DELETE FROM lake." + dataset + " WHERE dt = DATE '" + day + "'")
        connection.execute(
            "INSERT INTO lake." + dataset + " VALUES (DATE '" + day + "', 'new-" + role + "', 9.0)"
        )
    else:
        connection.execute(
            "INSERT INTO lake." + dataset + " VALUES (DATE '2026-03-03', ?, 1.0)",
            ["inserted-" + role],
        )
except Exception as exc:
    print("STAGE-REFUSED " + type(exc).__name__ + ": " + " | ".join(str(exc).splitlines())[:400])
    sys.exit(3)
open(os.path.join(gate, role + ".staged"), "w").close()
deadline = time.monotonic() + 60
while len(os.listdir(gate)) < 2:
    if time.monotonic() > deadline:
        print("TIMED-OUT waiting for the other writer to stage")
        sys.exit(4)
    time.sleep(0.05)
try:
    connection.execute("COMMIT")
except Exception as exc:
    print("REFUSED " + type(exc).__name__ + ": " + " | ".join(str(exc).splitlines())[:400])
    sys.exit(2)
print("OK")
sys.exit(0)
"""

_RETRY_CHILD = """
import json
import os
import sys
import time

from di_effect_data.io.storage.ducklake import connect_ducklake, run_ducklake_transaction

role, dataset, gate = sys.argv[1], sys.argv[2], sys.argv[3]
connection = connect_ducklake(catalog=os.environ["CATALOG"], data_path=os.environ["DATA"])

def work(lake):
    seen = lake.execute(
        "SELECT count(*) FROM lake." + dataset + " WHERE symbol LIKE 'seen-%'"
    ).fetchone()[0]
    lake.execute(
        "INSERT INTO lake." + dataset + " VALUES (DATE '2026-03-03', ?, 1.0)",
        ["seen-" + role + "-" + str(seen)],
    ).fetchall()
    lake.execute(
        "UPDATE lake." + dataset + " SET value = CAST(? AS DOUBLE)"
        " WHERE dt = DATE '2026-01-02' AND symbol = '600000.SH'",
        [role],
    ).fetchall()
    open(os.path.join(gate, role + ".staged"), "w").close()
    deadline = time.monotonic() + 60
    while len(os.listdir(gate)) < 2:
        if time.monotonic() > deadline:
            raise SystemExit("TIMED-OUT waiting for the other writer to stage")
        time.sleep(0.05)
    return seen

commit = run_ducklake_transaction(connection, work)
connection.close()
print(json.dumps({"attempts": commit.attempts, "seen": commit.value}))
"""

_EXHAUST_CHILD = """
import os
import sys
import time

from di_effect_data.io.storage.ducklake import DuckLakeError, connect_ducklake
from di_effect_data.io.storage.ducklake import run_ducklake_transaction

role, dataset, gate = sys.argv[1], sys.argv[2], sys.argv[3]
connection = connect_ducklake(catalog=os.environ["CATALOG"], data_path=os.environ["DATA"])
staged = os.path.join(gate, role + ".staged")
committed = os.path.join(gate, "winner.committed")

def wait_for_staged():
    deadline = time.monotonic() + 60
    while len([name for name in os.listdir(gate) if name.endswith(".staged")]) < 2:
        if time.monotonic() > deadline:
            raise SystemExit("TIMED-OUT waiting for the other writer to stage")
        time.sleep(0.05)

def work(lake):
    lake.execute(
        "INSERT INTO lake." + dataset + " VALUES (DATE '2026-05-05', 'work-marker', 5.0)"
    ).fetchall()
    lake.execute(
        "UPDATE lake." + dataset + " SET value = CAST(7.0 AS DOUBLE)"
        " WHERE dt = DATE '2026-01-02' AND symbol = '600000.SH'"
    ).fetchall()
    open(staged, "w").close()
    wait_for_staged()
    deadline = time.monotonic() + 60
    while not os.path.exists(committed):
        if time.monotonic() > deadline:
            raise SystemExit("TIMED-OUT waiting for the other writer to commit")
        time.sleep(0.05)

if role == "winner":
    connection.execute("BEGIN TRANSACTION")
    connection.execute(
        "UPDATE lake." + dataset + " SET value = CAST(2.0 AS DOUBLE)"
        " WHERE dt = DATE '2026-01-02' AND symbol = '600000.SH'"
    ).fetchall()
    open(staged, "w").close()
    wait_for_staged()
    connection.execute("COMMIT")
    open(committed, "w").close()
    print("OK")
else:
    try:
        run_ducklake_transaction(connection, work, attempts=1)
    except DuckLakeError as exc:
        print("EXHAUSTED " + str(exc).splitlines()[0][:160])
        sys.exit(2)
    print("UNEXPECTED-COMMIT")
    sys.exit(0)
"""

_SEED = [
    {"dt": date(2026, 1, 2), "symbol": "600000.SH", "value": 1.0},
    {"dt": date(2026, 1, 2), "symbol": "000001.SZ", "value": 2.0},
    {"dt": date(2026, 1, 5), "symbol": "600000.SH", "value": 3.0},
]

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def seeded() -> Iterator[tuple[object, str]]:
    """Return an open connection and a dataset holding the seed rows."""
    connection = ducklake_module.connect_ducklake(
        catalog=os.environ["DI_EFFECT_DUCKLAKE_CATALOG"],
        data_path=os.environ["DI_EFFECT_DUCKLAKE_DATA"],
    )
    dataset = f"race_{uuid4().hex[:10]}"
    ducklake_module.write_ducklake_dataset(
        connection, dataset, pa.Table.from_pylist(_SEED), mode="replace"
    )
    try:
        yield connection, dataset
    finally:
        connection.close()


# ============================================================================
# Private Helpers
# ============================================================================


def _spawn(source: str, *arguments: str) -> subprocess.Popen[str]:
    """Start one child process with the catalog and the data directory in its environment."""
    environment = dict(os.environ)
    environment["CATALOG"] = os.environ["DI_EFFECT_DUCKLAKE_CATALOG"]
    environment["DATA"] = os.environ["DI_EFFECT_DUCKLAKE_DATA"]
    return subprocess.Popen(
        [sys.executable, "-c", source, *arguments],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=environment,
    )


def _child(role: str, dataset: str, mode: str, gate: Path) -> subprocess.Popen[str]:
    """Start one contender process, which stages and waits for its peer in *gate*."""
    return _spawn(_CHILD, role, mode, dataset, str(gate))


def _collect(processes: Sequence[subprocess.Popen[str]]) -> list[tuple[int, str]]:
    """Read every child to its end; a timed-out run kills and reaps what it started."""
    outcomes = []
    try:
        for process in processes:
            output, _ = process.communicate(timeout=120)
            outcomes.append((process.returncode, output or ""))
    finally:
        for process in processes:
            if process.poll() is None:
                process.kill()
                process.wait()
    return outcomes


def _run_pair(dataset: str, mode: str) -> list[tuple[int, str]]:
    """Run two contenders that have both staged before either commits."""
    with tempfile.TemporaryDirectory() as gate:
        first = _child("1", dataset, mode, Path(gate))
        second = _child("2", dataset, mode, Path(gate))
        return _collect((first, second))


def _run_roles(source: str, dataset: str, roles: Sequence[str]) -> list[tuple[int, str]]:
    """Run one child per role, all sharing one gate directory, and collect their outcomes."""
    with tempfile.TemporaryDirectory() as gate:
        return _collect([_spawn(source, role, dataset, gate) for role in roles])


def _snapshot_count(connection: object) -> int:
    return len(ducklake_module.list_ducklake_snapshots(connection))


# ============================================================================
# Tests
# ============================================================================


def test_a_concurrent_update_of_the_same_rows_is_refused(seeded: tuple[object, str]) -> None:
    connection, dataset = seeded
    snapshots_before = _snapshot_count(connection)

    outcomes = _run_pair(dataset, "update")

    assert sorted(code for code, _ in outcomes) == [0, 2], outcomes
    assert _snapshot_count(connection) == snapshots_before + 1

    winner = next(output for code, output in outcomes if code == 0)
    loser = next(output for code, output in outcomes if code == 2)
    # Both children staged before either committed, so a refusal here is the catalog's conflict at
    # commit; a statement that failed at stage would have exited with 3 and no test would pass.
    assert loser.startswith("REFUSED"), loser
    assert "TransactionException" in loser, loser
    assert "Transaction conflict" in loser, loser
    assert "OK" in winner

    rows = ducklake_module.read_ducklake_dataset(connection, dataset).to_pylist()
    changed = {row["value"] for row in rows if row["dt"] == date(2026, 1, 2)}
    assert len(changed) == 1, "every row must show one writer's value"
    assert changed <= {1.0, 2.0}


def test_a_refused_transaction_leaves_no_residue(seeded: tuple[object, str]) -> None:
    connection, dataset = seeded
    rows_before = ducklake_module.read_ducklake_dataset(connection, dataset).num_rows
    snapshots_before = _snapshot_count(connection)

    _run_pair(dataset, "update")

    rows_after = ducklake_module.read_ducklake_dataset(connection, dataset).to_pylist()
    assert len(rows_after) == rows_before
    assert _snapshot_count(connection) == snapshots_before + 1
    untouched = [row["value"] for row in rows_after if row["dt"] == date(2026, 1, 5)]
    assert untouched == [3.0], "the refused transaction must leave other rows alone"
    changed = {row["value"] for row in rows_after if row["dt"] == date(2026, 1, 2)}
    assert len(changed) == 1, "no row may hold a half-applied value"


def test_concurrent_inserts_both_survive(seeded: tuple[object, str]) -> None:
    connection, dataset = seeded
    snapshots_before = _snapshot_count(connection)

    outcomes = _run_pair(dataset, "insert")

    assert [code for code, _ in outcomes] == [0, 0], outcomes
    assert _snapshot_count(connection) == snapshots_before + 2
    inserted = [
        row
        for row in ducklake_module.read_ducklake_dataset(connection, dataset).to_pylist()
        if row["dt"] == date(2026, 3, 3)
    ]
    assert len(inserted) == 2


def test_two_replacements_of_one_dataset_do_not_both_commit(seeded: tuple[object, str]) -> None:
    connection, dataset = seeded
    snapshots_before = _snapshot_count(connection)

    outcomes = _run_pair(dataset, "replace")

    assert sorted(code for code, _ in outcomes) == [0, 2], outcomes
    assert _snapshot_count(connection) == snapshots_before + 1
    loser = next(output for code, output in outcomes if code == 2)
    assert "TransactionException" in loser, loser
    assert "Transaction conflict" in loser, loser
    winner = "1" if outcomes[0][0] == 0 else "2"
    april = [
        row
        for row in ducklake_module.read_ducklake_dataset(connection, dataset).to_pylist()
        if row["dt"] >= date(2026, 4, 1)
    ]
    assert [(row["dt"], row["symbol"], row["value"]) for row in april] == [
        (date(2026, 4, int(winner)), "new-" + winner, 9.0)
    ]


def test_the_losing_runner_reads_the_winners_state_on_retry(
    seeded: tuple[object, str],
) -> None:
    connection, dataset = seeded

    outcomes = _run_roles(_RETRY_CHILD, dataset, ("1", "2"))

    assert [code for code, _ in outcomes] == [0, 0], outcomes
    results = [json.loads(output.strip().splitlines()[-1]) for _code, output in outcomes]
    assert sorted(result["attempts"] for result in results) == [1, 2]
    assert sorted(result["seen"] for result in results) == [0, 1]
    markers = {
        row["symbol"]
        for row in ducklake_module.read_ducklake_dataset(connection, dataset).to_pylist()
        if row["symbol"].startswith("seen-")
    }
    assert markers == {
        "seen-" + role + "-" + str(result["seen"])
        for role, result in zip(("1", "2"), results, strict=True)
    }


def test_an_exhausted_runner_leaves_no_row_of_its_work(seeded: tuple[object, str]) -> None:
    connection, dataset = seeded
    snapshots_before = _snapshot_count(connection)

    outcomes = _run_roles(_EXHAUST_CHILD, dataset, ("winner", "loser"))

    assert outcomes[0][0] == 0, outcomes[0][1]
    assert "OK" in outcomes[0][1]
    assert outcomes[1][0] == 2, outcomes[1][1]
    assert "EXHAUSTED" in outcomes[1][1]
    assert "1 attempts" in outcomes[1][1]
    rows = ducklake_module.read_ducklake_dataset(connection, dataset).to_pylist()
    assert [row for row in rows if row["symbol"] == "work-marker"] == []
    rewritten = {
        row["value"]
        for row in rows
        if row["dt"] == date(2026, 1, 2) and row["symbol"] == "600000.SH"
    }
    assert rewritten == {2.0}
    assert _snapshot_count(connection) == snapshots_before + 1

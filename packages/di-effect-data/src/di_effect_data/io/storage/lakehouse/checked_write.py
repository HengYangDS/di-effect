"""A lake write locked to the snapshot its check read.

Responsibility: Run a write that rests on a check, and commit it only when every table the check
read is the same at the commit as at the check's snapshot.
Usage: Read a check's tables at one snapshot, decide outside any transaction, then call
``run_checked_write`` with those tables, that snapshot and the write.
Boundary: One catalog. No check, verdict table or lease; a stale check is the caller's to repeat.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from collections.abc import Callable
from collections.abc import Generator
from collections.abc import Sequence
from contextlib import contextmanager

from di_effect_data.io.storage.ducklake import DuckLakeCommit
from di_effect_data.io.storage.ducklake import run_ducklake_transaction
from di_effect_data.io.storage.lakehouse._duckdb import count
from di_effect_data.io.storage.lakehouse._duckdb import execute
from di_effect_data.io.storage.lakehouse._duckdb import fetch
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier

# ============================================================================
# Types and Constants
# ============================================================================

_RETRIES = "ducklake_max_retry_count"
_TABLE_PARTS = 2


class StaleCheckError(LakeError):
    """A table changed after a check read it, so the write that rests on the check was refused."""


# ============================================================================
# Public API
# ============================================================================


def run_checked_write[T](
    connection: object,
    work: Callable[[object], T],
    *,
    tables: Sequence[str],
    snapshot: int,
    attempts: int = 10,
    alias: str = "lake",
) -> DuckLakeCommit[T]:
    """Run a write that commits only when the tables its check read have not changed.

    The tables are compared inside the write's transaction, before ``work`` runs. DuckLake's own
    commit retry is off meanwhile, so the commit takes the very next snapshot or is refused, and no
    change can lie between the comparison and the commit. A refused commit waits as long as
    DuckLake would have, then compares and writes again in a new transaction.

    The connection must hold no open transaction, and ``work`` must neither commit nor roll back.

    Args:
        connection: An open DuckDB connection with the lake catalog attached.
        work: Writes through the connection and returns a value; called once per attempt.
        tables: The ``namespace.table`` names the check read; ``work`` may write to them too.
        snapshot: The catalog snapshot the check read them at.
        attempts: The most transactions to try, at least one.
        alias: The name the lake catalog is attached under.

    Returns:
        The value of the attempt that committed, and how many attempts it took.

    Raises:
        StaleCheckError: A table changed since the snapshot, or the two cannot be compared.
        LakeError: A named table does not exist, or the connection holds an open transaction.
        DuckLakeError: Every attempt was refused, or a commit failed for another reason.
    """
    alias = plain_identifier(alias, field="alias")
    if isinstance(tables, str) or not tables:
        raise ValueError("tables must name at least one table the check read")
    checked = tuple(_table(table) for table in tables)
    if isinstance(snapshot, bool) or not isinstance(snapshot, int) or snapshot < 0:
        raise ValueError(f"snapshot must be a non-negative integer, not {snapshot!r}")

    waits = _waits(connection)

    def guarded(lake: object) -> T:
        # The transaction takes its snapshot at its first lake statement, so after this wait.
        time.sleep(next(waits))
        _require_unchanged(lake, checked, snapshot, alias=alias)
        return work(lake)

    with _no_commit_retry(connection):
        return run_ducklake_transaction(connection, guarded, attempts=attempts, alias=alias)


# ============================================================================
# Private Helpers
# ============================================================================


def _table(value: str) -> tuple[str, str]:
    """Return the namespace and name of a ``namespace.table``."""
    parts = value.split(".")
    if len(parts) != _TABLE_PARTS:
        raise ValueError(f"a checked table must be namespace.table, not {value!r}")
    return plain_identifier(parts[0], field="namespace"), plain_identifier(parts[1], field="table")


@contextmanager
def _no_commit_retry(connection: object) -> Generator[None]:
    """Let DuckLake refuse this connection's overtaken commit, and restore its setting after."""
    # A connection with an open transaction fails here, while there is no setting to restore yet.
    execute(connection, "BEGIN TRANSACTION")
    execute(connection, "ROLLBACK")
    [(value, scope)] = fetch(
        connection, "SELECT value, scope FROM duckdb_settings() WHERE name = ?", (_RETRIES,)
    )
    # DuckLake reads a connection's own value before the instance's, so only this one is certain.
    execute(connection, f"SET SESSION {_RETRIES} = 0")
    try:
        yield
    finally:
        own = scope == "LOCAL"
        execute(
            connection,
            f"SET SESSION {_RETRIES} = {value}" if own else f"RESET SESSION {_RETRIES}",
        )


def _waits(connection: object) -> Generator[float]:
    """Yield the seconds to wait before each attempt: none, then DuckLake's own growing waits."""
    [(milliseconds, growth)] = fetch(
        connection,
        "SELECT current_setting('ducklake_retry_wait_ms'),"
        " current_setting('ducklake_retry_backoff')",
    )
    wait = float(str(milliseconds)) / 1000
    yield 0.0
    while True:
        yield wait
        wait *= float(str(growth))


def _require_unchanged(
    connection: object, tables: Sequence[tuple[str, str]], snapshot: int, *, alias: str
) -> None:
    """Refuse when a table differs between the check's snapshot and this transaction's."""
    now = count(connection, f"SELECT id FROM {alias}.current_snapshot()")  # noqa: S608
    [(listed, definitions)] = fetch(
        connection,
        "SELECT count(*), count(DISTINCT schema_version)"  # noqa: S608
        f" FROM {alias}.snapshots() WHERE snapshot_id BETWEEN ? AND ?",
        (snapshot, now),
    )
    if not listed or listed != now - snapshot + 1:
        raise StaleCheckError(
            f"the catalog does not list every snapshot from {snapshot} to {now},"
            " so the checked tables cannot be compared"
        )
    if definitions != 1:
        raise StaleCheckError(f"a table definition changed after snapshot {snapshot}")
    for namespace, name in tables:
        # A missing table is refused here, also when nothing was committed since the check.
        fetch(connection, f"SELECT 1 FROM {alias}.{namespace}.{name} LIMIT 0")  # noqa: S608
        if now > snapshot and fetch(
            connection,
            f"SELECT 1 FROM ducklake_table_changes('{alias}', '{namespace}', '{name}',"  # noqa: S608
            f" {snapshot + 1}, {now}) LIMIT 1",
        ):
            raise StaleCheckError(
                f"{namespace}.{name} changed after the check read it at snapshot {snapshot}"
            )

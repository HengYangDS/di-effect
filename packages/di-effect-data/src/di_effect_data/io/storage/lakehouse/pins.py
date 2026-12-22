"""Pin registry, shared advisory lock and fail-closed pinned reads.

Responsibility: Declare the pin registry schema, register and release a run's catalog snapshot
pins under one shared advisory lock, and read a ``(catalog, snapshot_id)`` pin vector, refusing a
missing pin, an absent or expired snapshot and a read past the reproducibility horizon.
Usage: Pass a DB-API connection to the registry functions and a DuckDB connection with the lake
catalog attached to ``read_pinned``; the caller commits.
Boundary: No connection lifecycle, no transaction commit and no catalog write.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from datetime import datetime
from datetime import timedelta

from attrs import frozen

from di_effect_adapters.database.sql.execution.dbapi import DbApiConnection
from di_effect_adapters.database.sql.execution.dbapi import close_cursor
from di_effect_adapters.database.sql.execution.dbapi import dbapi_connection
from di_effect_adapters.database.sql.execution.dbapi import open_dbapi_cursor
from di_effect_data.io.storage.ducklake import list_ducklake_snapshots
from di_effect_data.io.storage.ducklake import read_ducklake_dataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier
from di_effect_data.io.storage.lakehouse.run_manifest import Cut
from di_effect_data.io.storage.lakehouse.run_manifest import RunManifest

# ============================================================================
# Types and Constants
# ============================================================================

PIN_CLASSES: tuple[str, ...] = ("run", "reproducibility")
REGISTRY_SCHEMA = "lake_pin_registry"
REGISTRY_TABLE = f"{REGISTRY_SCHEMA}.pin"
REGISTRY_COLUMNS: tuple[str, ...] = (
    "run_id",
    "catalog",
    "snapshot_id",
    "commit_ts",
    "pin_class",
    "created_at",
    "released_at",
)
# One 64-bit key shared by pin registration, pin release and the keep-set job.
REGISTRY_LOCK_KEY = 7_465_330_001_001
REGISTRY_DDL: tuple[str, ...] = (
    f"CREATE SCHEMA IF NOT EXISTS {REGISTRY_SCHEMA}",
    (
        f"CREATE TABLE IF NOT EXISTS {REGISTRY_TABLE} ("
        "run_id TEXT NOT NULL, "
        "catalog TEXT NOT NULL, "
        "snapshot_id BIGINT NOT NULL, "
        "commit_ts TIMESTAMPTZ NOT NULL, "
        "pin_class TEXT NOT NULL, "
        "created_at TIMESTAMPTZ NOT NULL, "
        "released_at TIMESTAMPTZ, "
        "PRIMARY KEY (run_id, catalog), "
        f"CHECK (pin_class IN ({', '.join(repr(name) for name in PIN_CLASSES)}))"
        ")"
    ),
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class PinRow:
    """One unreleased pin of the registry.

    Attributes:
        run_id: The run that pinned the snapshot.
        catalog: The catalog the pin names.
        snapshot_id: The pinned catalog snapshot.
        commit_ts: The catalog's commit time for that snapshot.
        pin_class: ``run`` or ``reproducibility``.
        created_at: When the pin was registered.
    """

    run_id: str
    catalog: str
    snapshot_id: int
    commit_ts: datetime
    pin_class: str
    created_at: datetime


@frozen
class PinnedRead:
    """One table to read at the snapshot its catalog is pinned to.

    Attributes:
        catalog: The catalog name in the cut vector.
        dataset: The table's name in that catalog, optionally schema-qualified.
        alias: The name the catalog is attached under.
    """

    catalog: str
    dataset: str
    alias: str = "lake"

    def __attrs_post_init__(self) -> None:
        """Refuse a read that does not name a catalog, table and alias."""
        plain_identifier(self.catalog, field="catalog")
        plain_identifier(self.alias, field="alias")
        if not isinstance(self.dataset, str) or not self.dataset.strip():
            raise ValueError("dataset must be non-empty text")


def ensure_registry(connection: object) -> None:
    """Create the pin registry schema and table when absent."""
    target = dbapi_connection(connection, label="pin registry connection")
    for statement in REGISTRY_DDL:
        _execute(target, statement)


def acquire_lock(connection: object) -> int:
    """Take the shared registry advisory lock and return the lock key."""
    target = dbapi_connection(connection, label="pin registry connection")
    _execute(target, "SELECT pg_advisory_lock(%s)", (REGISTRY_LOCK_KEY,))
    return REGISTRY_LOCK_KEY


def release_lock(connection: object) -> None:
    """Release the shared registry advisory lock."""
    target = dbapi_connection(connection, label="pin registry connection")
    _execute(target, "SELECT pg_advisory_unlock(%s)", (REGISTRY_LOCK_KEY,))


def register_pins(
    connection: object,
    manifest: RunManifest,
    *,
    pin_class: str,
    created_at: datetime,
) -> None:
    """Insert one pin row per cut entry under the shared lock.

    Raises:
        ValueError: The pin class is unknown or the creation time is not timezone-aware.
    """
    if pin_class not in PIN_CLASSES:
        raise ValueError(f"pin_class must be one of {PIN_CLASSES}, not {pin_class!r}")
    created = _aware(created_at, "created_at")
    target = dbapi_connection(connection, label="pin registry connection")
    ensure_registry(target)
    acquire_lock(target)
    try:
        for entry in manifest.cut.entries:
            _execute(
                target,
                f"INSERT INTO {REGISTRY_TABLE} (run_id, catalog, snapshot_id, commit_ts,"  # noqa: S608
                " pin_class, created_at, released_at) VALUES (%s, %s, %s, %s, %s, %s, NULL)",
                (
                    manifest.run_id,
                    entry.catalog,
                    entry.snapshot_id,
                    entry.commit_ts,
                    pin_class,
                    created,
                ),
            )
    finally:
        release_lock(target)


def release_pins(connection: object, run_id: str, *, released_at: datetime) -> None:
    """Set ``released_at`` for one run's unreleased pins under the shared lock."""
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("run_id must be non-empty text")
    released = _aware(released_at, "released_at")
    target = dbapi_connection(connection, label="pin registry connection")
    acquire_lock(target)
    try:
        _execute(
            target,
            f"UPDATE {REGISTRY_TABLE} SET released_at = %s"  # noqa: S608
            " WHERE run_id = %s AND released_at IS NULL",
            (released, run_id),
        )
    finally:
        release_lock(target)


def unreleased_pins(connection: object) -> tuple[PinRow, ...]:
    """Return the registry's pins whose ``released_at`` is null."""
    target = dbapi_connection(connection, label="pin registry connection")
    rows = _fetchall(
        target,
        f"SELECT run_id, catalog, snapshot_id, commit_ts, pin_class, created_at"  # noqa: S608
        f" FROM {REGISTRY_TABLE} WHERE released_at IS NULL",
    )
    return tuple(
        PinRow(
            run_id=str(row[0]),
            catalog=str(row[1]),
            snapshot_id=_int(row[2]),
            commit_ts=_aware(row[3], "commit_ts"),
            pin_class=str(row[4]),
            created_at=_aware(row[5], "created_at"),
        )
        for row in rows
    )


def require_pins(cut: Cut, pins: Sequence[PinRow]) -> None:
    """Refuse a cut with a catalog whose snapshot has no unreleased pin.

    Raises:
        LakeError: A catalog in the cut has no pin naming its snapshot.
    """
    for entry in cut.entries:
        matching = [
            pin
            for pin in pins
            if pin.catalog == entry.catalog and pin.snapshot_id == entry.snapshot_id
        ]
        if matching:
            continue
        if any(pin.catalog == entry.catalog for pin in pins):
            other = next(pin for pin in pins if pin.catalog == entry.catalog)
            raise LakeError(
                f"pin for catalog {entry.catalog!r} names snapshot {other.snapshot_id},"
                f" not {entry.snapshot_id}"
            )
        raise LakeError(f"pinned read has no pin for catalog {entry.catalog!r}")


def require_horizon(cut: Cut, *, now: datetime, reproducibility_horizon: timedelta) -> None:
    """Refuse a cut whose commit time is past the reproducibility horizon.

    Raises:
        ValueError: The horizon is negative or the time is not timezone-aware.
        LakeError: A cut entry is older than the horizon.
    """
    current = _aware(now, "now")
    if not isinstance(reproducibility_horizon, timedelta) or reproducibility_horizon < timedelta(
        seconds=0
    ):
        raise ValueError("reproducibility_horizon must be a non-negative timedelta")
    for entry in cut.entries:
        if current - entry.commit_ts > reproducibility_horizon:
            raise LakeError(
                f"pinned read of catalog {entry.catalog!r} snapshot {entry.snapshot_id}"
                " is past the reproducibility horizon"
            )


def read_pinned(
    connection: object,
    reads: Sequence[PinnedRead],
    *,
    cut: Cut,
    pins: Sequence[PinRow],
    now: datetime,
    reproducibility_horizon: timedelta,
) -> dict[tuple[str, str], object]:
    """Read each table at the snapshot its catalog is pinned to, failing closed.

    Returns:
        A mapping of ``(catalog, dataset)`` to the PyArrow table read at the pinned snapshot.
    """
    require_pins(cut, pins)
    require_horizon(cut, now=now, reproducibility_horizon=reproducibility_horizon)
    chosen = tuple(reads)
    if not chosen:
        raise ValueError("at least one read is required")
    catalogs = {entry.catalog for entry in cut.entries}
    for read in chosen:
        if read.catalog not in catalogs:
            raise LakeError(f"pinned read names catalog {read.catalog!r} not in the cut")
        plain_identifier(read.alias, field="alias")
    tables: dict[tuple[str, str], object] = {}
    for read in chosen:
        entry = cut.entry(read.catalog)
        if not _snapshot_present(connection, alias=read.alias, snapshot_id=entry.snapshot_id):
            raise LakeError(
                f"pinned snapshot {entry.snapshot_id} of catalog {read.catalog!r}"
                " is not in the catalog (expired)"
            )
        tables[(read.catalog, read.dataset)] = read_ducklake_dataset(
            connection, read.dataset, snapshot=entry.snapshot_id, alias=read.alias
        )
    return tables


# ============================================================================
# Private Helpers
# ============================================================================


def _execute(
    connection: DbApiConnection,
    statement: str,
    parameters: tuple[object, ...] = (),
) -> None:
    """Run one registry statement on its own cursor and close it."""
    cursor = open_dbapi_cursor(connection, label="pin registry cursor")
    try:
        cursor.execute(statement, parameters)
    finally:
        close_cursor(cursor)


def _fetchall(connection: DbApiConnection, statement: str) -> list[tuple[object, ...]]:
    """Run one registry query on its own cursor and return every row."""
    cursor = open_dbapi_cursor(connection, label="pin registry cursor")
    try:
        cursor.execute(statement)
        return [tuple(row) for row in cursor.fetchall()]
    finally:
        close_cursor(cursor)


def _snapshot_present(connection: object, *, alias: str, snapshot_id: int) -> bool:
    """Return whether the catalog attached as ``alias`` still holds that snapshot."""
    snapshots = list_ducklake_snapshots(connection, alias=alias)
    return any(snapshot.snapshot_id == snapshot_id for snapshot in snapshots)


def _int(value: object) -> int:
    """Return a non-bool integer from a registry row, else refuse."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"snapshot_id must be an integer, not {value!r}")
    return value


def _aware(value: object, field_name: str) -> datetime:
    """Return a timezone-aware datetime, else refuse."""
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            raise ValueError(f"{field_name} must be ISO text, not {value!r}") from None
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be a timezone-aware datetime, not {value!r}")
    return value

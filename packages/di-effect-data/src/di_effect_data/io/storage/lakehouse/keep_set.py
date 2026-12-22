"""Keep-set expiry job over the pin registry and a DuckLake catalog.

Responsibility: Take the shared registry lock, read unreleased pins, list old snapshots, diff
them with the pins under the lock, expire only explicit unpinned snapshot versions, and export
each expiring snapshot's id, time and changes to a non-expiring audit table.
Usage: Call ``run_keep_set`` with a DuckDB connection whose lake catalog is attached under
``alias`` and a DB-API connection to the pin registry; the caller commits both.
Boundary: No connection lifecycle and no ``older_than`` expiry.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import UTC
from datetime import datetime
from datetime import timedelta

from attrs import frozen

from di_effect_data.io.storage.ducklake import DuckLakeSnapshot
from di_effect_data.io.storage.ducklake import list_ducklake_snapshots
from di_effect_data.io.storage.lakehouse._duckdb import execute
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier
from di_effect_data.io.storage.lakehouse.pins import acquire_lock
from di_effect_data.io.storage.lakehouse.pins import release_lock
from di_effect_data.io.storage.lakehouse.pins import unreleased_pins

# ============================================================================
# Types and Constants
# ============================================================================

AUDIT_TABLE = "lake_expiry_audit"

# ============================================================================
# Public API
# ============================================================================


@frozen
class KeepSetResult:
    """What one keep-set run saw and expired.

    Attributes:
        candidates: The snapshot ids older than the keep window, from the dry-run list.
        kept: The candidate ids not expired because a pin named them.
        expired: The snapshot ids expired by explicit version.
    """

    candidates: tuple[int, ...]
    kept: tuple[int, ...]
    expired: tuple[int, ...]


def run_keep_set(
    lake_connection: object,
    registry_connection: object,
    *,
    catalog: str,
    alias: str,
    now: datetime,
    older_than: timedelta,
    actor: str,
) -> KeepSetResult:
    """Expire unpinned snapshots older than the keep window by explicit version.

    Raises:
        ValueError: A name is not a plain identifier, the time is not timezone-aware, the window
            is negative, or the actor is empty.
    """
    plain_identifier(catalog, field="catalog")
    plain_identifier(alias, field="alias")
    current = _aware(now, "now")
    if not isinstance(older_than, timedelta) or older_than < timedelta(0):
        raise ValueError("older_than must be a non-negative timedelta")
    if not isinstance(actor, str) or not actor.strip():
        raise ValueError("actor must be non-empty text")
    acquire_lock(registry_connection)
    try:
        return _run(
            lake_connection, registry_connection, catalog, alias, current, older_than, actor
        )
    finally:
        release_lock(registry_connection)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(
    lake_connection: object,
    registry_connection: object,
    catalog: str,
    alias: str,
    now: datetime,
    older_than: timedelta,
    actor: str,
) -> KeepSetResult:
    """Do the locked work: list, diff, recheck, expire explicit versions and audit."""
    first_pins = _pinned_ids(registry_connection, catalog)
    snapshots = list_ducklake_snapshots(lake_connection, alias=alias)
    cutoff = now - older_than
    candidates = tuple(
        snapshot for snapshot in snapshots if _instant(snapshot.snapshot_time) < cutoff
    )
    after_first = tuple(
        snapshot for snapshot in candidates if snapshot.snapshot_id not in first_pins
    )
    rechecked = _pinned_ids(registry_connection, catalog)
    expiring = tuple(snapshot for snapshot in after_first if snapshot.snapshot_id not in rechecked)
    expired = {snapshot.snapshot_id for snapshot in expiring}
    if expiring:
        _export_audit(lake_connection, alias=alias, snapshots=expiring, now=now, actor=actor)
        versions = ", ".join(str(snapshot.snapshot_id) for snapshot in expiring)
        execute(
            lake_connection,
            f"CALL ducklake_expire_snapshots('{alias}', versions => [{versions}])",
        )
    return KeepSetResult(
        candidates=tuple(snapshot.snapshot_id for snapshot in candidates),
        kept=tuple(
            snapshot.snapshot_id for snapshot in candidates if snapshot.snapshot_id not in expired
        ),
        expired=tuple(snapshot.snapshot_id for snapshot in expiring),
    )


def _pinned_ids(registry_connection: object, catalog: str) -> set[int]:
    """Return the snapshot ids pinned for ``catalog`` by unreleased pins."""
    return {
        pin.snapshot_id for pin in unreleased_pins(registry_connection) if pin.catalog == catalog
    }


def _export_audit(
    connection: object,
    *,
    alias: str,
    snapshots: tuple[DuckLakeSnapshot, ...],
    now: datetime,
    actor: str,
) -> None:
    """Create the non-expiring audit table when absent and append one row per snapshot."""
    execute(
        connection,
        f"CREATE TABLE IF NOT EXISTS {alias}.main.{AUDIT_TABLE} ("
        "snapshot_id BIGINT, snapshot_time TIMESTAMP WITH TIME ZONE, changes VARCHAR,"
        " expired_at TIMESTAMP WITH TIME ZONE, actor VARCHAR)",
    )
    for snapshot in snapshots:
        execute(
            connection,
            f"INSERT INTO {alias}.main.{AUDIT_TABLE} VALUES (?, ?, ?, ?, ?)",  # noqa: S608
            (
                snapshot.snapshot_id,
                _instant(snapshot.snapshot_time),
                _changes_text(snapshot.changes),
                now,
                actor,
            ),
        )


def _changes_text(changes: object) -> str:
    """Return a snapshot's changes as text that keeps every changed table."""
    if changes is None:
        return ""
    if isinstance(changes, str):
        return changes
    return json.dumps(changes, sort_keys=True, default=str)


def _instant(value: object) -> datetime:
    """Return a timezone-aware instant; a naive timestamp is read as UTC."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime):
        raise TypeError(f"snapshot time must be a datetime, not {value!r}")
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=UTC)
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

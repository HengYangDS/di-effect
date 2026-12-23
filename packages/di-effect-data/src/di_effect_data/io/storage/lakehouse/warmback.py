"""Lakehouse warm-back.

Responsibility: Read the export manifest at the current state or a pinned snapshot and load each
partition whose recorded stamp the holder lacks, verifying the holder's read-back stamp before
recording the stamp.
Usage: Call ``warm_back`` with a DuckDB connection that already has the lake catalog attached, a
declaration and a ``WarmBackTarget``, once per table; a call of several tables is one call each,
and each partition's mark makes every call idempotent.
Boundary: No holder protocol implementation (that is the target's); no writes to the lake.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from typing import Protocol
from typing import cast

from attrs import frozen

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.storage.lakehouse._duckdb import count
from di_effect_data.io.storage.lakehouse._duckdb import fetch
from di_effect_data.io.storage.lakehouse._duckdb import registered
from di_effect_data.io.storage.lakehouse._duckdb import table_exists
from di_effect_data.io.storage.lakehouse._sql import date_literal
from di_effect_data.io.storage.lakehouse._sql import quoted
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier
from di_effect_data.io.storage.lakehouse.encoding import duckdb_stamp
from di_effect_data.io.storage.lakehouse.export import MANIFEST_SELECT
from di_effect_data.io.storage.lakehouse.export import MANIFEST_TABLE
from di_effect_data.io.storage.lakehouse.export import ManifestRevision

# ============================================================================
# Types and Constants
# ============================================================================


class WarmBackTarget(Protocol):
    """An OLAP holder the lakehouse warm-back loads partitions into."""

    def loaded(self, dataset: LakeDataset, day: date) -> tuple[str, str] | None:
        """Return the recorded high-water mark and fingerprint of the day, or ``None``."""
        ...

    def load(self, dataset: LakeDataset, day: date, rows: object) -> object:
        """Replace the holder's rows of the day with ``rows`` and return the rows it reads back.

        ``rows`` is a DuckDB relation in the lake's types; the read-back rows are in the lake's
        Arrow types, with UTC instants for timestamps.
        """
        ...

    def record(
        self,
        dataset: LakeDataset,
        day: date,
        *,
        high_water_mark: str,
        fingerprint: str,
    ) -> None:
        """Record the verified mark of the day."""
        ...


@frozen
class WarmBack:
    """What one warm-back did.

    Attributes:
        loaded: The days it loaded and verified.
        unchanged: The days whose recorded high-water mark and fingerprint matched the manifest's.
    """

    loaded: tuple[date, ...]
    unchanged: tuple[date, ...]


# ============================================================================
# Public API
# ============================================================================


def warm_back(
    connection: object,
    dataset: LakeDataset,
    target: WarmBackTarget,
    *,
    through: date,
    snapshot: int | None = None,
    alias: str = "lake",
) -> WarmBack:
    """Warm back exported partitions up to ``through`` into an OLAP holder.

    For each partition of the manifest, up to ``through``, the holder's recorded high-water mark
    and fingerprint are compared with the manifest's latest revision. When either differs, the
    partition's rows are read at the same snapshot and handed to ``target.load``; the rows the
    holder reads back must stamp as the manifest's rows, and only then is the stamp recorded. A
    revision can keep the high-water mark (a late row under an older watermark), so the fingerprint
    is compared too. A crash before the record leaves the old stamp, so the next run loads and
    verifies the partition again.

    Args:
        connection: An open DuckDB connection with the lake catalog attached.
        dataset: The table's declaration.
        target: The OLAP holder.
        through: The last day to warm back.
        snapshot: A catalog version to pin the manifest and the rows at, or ``None`` for the
            current state.
        alias: The name the lake catalog is attached under.

    Raises:
        LakeError: The read-back rows hold another day or stamp differently from the manifest.
    """
    alias = plain_identifier(alias, field="alias")
    pin = _pin(snapshot)
    if not table_exists(connection, MANIFEST_TABLE, alias=alias):
        return WarmBack(loaded=(), unchanged=())
    revisions = _latest_revisions(connection, dataset, through, alias=alias, pin=pin)
    loaded: list[date] = []
    unchanged: list[date] = []
    for revision in revisions:
        day = revision.partition_day
        recorded = target.loaded(dataset, day)
        if recorded == (revision.high_water_mark, revision.fingerprint):
            unchanged.append(day)
            continue
        columns = ", ".join(quoted(column.name) for column in dataset.columns)
        statement = (
            f"SELECT {columns} FROM {alias}.{dataset.qualified}{pin}"  # noqa: S608
            f" WHERE {quoted(dataset.partition_column)} = {date_literal(day)}"
        )
        rows = cast("DynamicValue", connection).sql(statement)
        _verify(connection, dataset, day, revision, target.load(dataset, day, rows))
        target.record(
            dataset,
            day,
            high_water_mark=revision.high_water_mark,
            fingerprint=revision.fingerprint,
        )
        loaded.append(day)
    return WarmBack(loaded=tuple(loaded), unchanged=tuple(unchanged))


def rebuild_projection(
    connection: object,
    dataset: LakeDataset,
    target: WarmBackTarget,
    *,
    snapshot: int | None = None,
    alias: str = "lake",
) -> WarmBack:
    """Rebuild a warehouse projection from every day the lake export manifest lists for it.

    Reads the export manifest at the current state or ``snapshot`` and warms back every day it
    lists for ``dataset``, up to the latest day it lists, with the warm-back verification and
    mark ledger. A catalog without the manifest, or a manifest that lists no day for the table,
    returns an empty result without calling the target.

    Raises:
        LakeError: The read-back rows hold another day or stamp differently from the manifest.
        ValueError: The alias or the snapshot is invalid.
    """
    alias = plain_identifier(alias, field="alias")
    pin = _pin(snapshot)
    if not table_exists(connection, MANIFEST_TABLE, alias=alias):
        return WarmBack(loaded=(), unchanged=())
    latest = _latest_day(connection, dataset, alias=alias, pin=pin)
    if latest is None:
        return WarmBack(loaded=(), unchanged=())
    return warm_back(connection, dataset, target, through=latest, snapshot=snapshot, alias=alias)


# ============================================================================
# Private Helpers
# ============================================================================


def _latest_day(
    connection: object,
    dataset: LakeDataset,
    *,
    alias: str,
    pin: str,
) -> date | None:
    """Return the latest day the manifest lists for ``dataset``, or ``None``."""
    rows = fetch(
        connection,
        f"SELECT max(partition_day) FROM {alias}.{MANIFEST_TABLE}{pin}"  # noqa: S608
        " WHERE dataset = ?",
        (dataset.qualified,),
    )
    if not rows or rows[0][0] is None:
        return None
    return cast("date", rows[0][0])


def _pin(snapshot: int | None) -> str:
    """Return the snapshot clause of a read, or nothing for the current state."""
    if snapshot is None:
        return ""
    if isinstance(snapshot, bool) or not isinstance(snapshot, int) or snapshot < 0:
        raise ValueError("snapshot must be a non-negative integer")
    return f" AT (VERSION => {snapshot})"


def _latest_revisions(
    connection: object,
    dataset: LakeDataset,
    through: date,
    *,
    alias: str,
    pin: str,
) -> list[ManifestRevision]:
    """Return each exported day's latest manifest revision up to ``through``, in day order."""
    rows = fetch(
        connection,
        f"SELECT {MANIFEST_SELECT} FROM {alias}.{MANIFEST_TABLE}{pin}"  # noqa: S608
        " WHERE dataset = ? AND partition_day <= ? ORDER BY partition_day, revision",
        (dataset.qualified, through),
    )
    latest: dict[date, ManifestRevision] = {}
    for row in rows:
        revision = ManifestRevision.from_row(row)
        latest[revision.partition_day] = revision
    return [latest[day] for day in sorted(latest)]


def _verify(
    connection: object,
    dataset: LakeDataset,
    day: date,
    revision: ManifestRevision,
    readback: object,
) -> None:
    """Require the holder's read-back rows to be the day's rows the manifest stamps."""
    label = f"{dataset.qualified} {day.isoformat()}"
    with registered(connection, readback, prefix="_lakehouse_readback") as name:
        outside = count(
            connection,
            f"SELECT count(*) FROM {name}"  # noqa: S608
            f" WHERE {quoted(dataset.partition_column)} IS DISTINCT FROM {date_literal(day)}",
        )
        if outside:
            raise LakeError(f"{label}: the holder reads back {outside} rows outside the day")
        stamp = duckdb_stamp(connection, dataset, name)
    expected = revision.stamp()
    if stamp != expected:
        raise LakeError(
            f"{label}: the holder reads back {stamp}, the manifest holds {expected};"
            " the mark is not recorded"
        )

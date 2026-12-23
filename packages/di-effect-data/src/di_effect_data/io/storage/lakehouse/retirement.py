"""Retirement of exported warehouse partitions.

Responsibility: Decide which held warehouse partitions past the service window may be deleted
after their export to the lake and the reconciliation of their stamps with the export manifest.
Usage: Call ``retirable_partitions`` with each held partition's stamp and the last day past the
service window; the caller deletes the days it returns.
Boundary: Does not delete in the warehouse, read the warehouse or write the lake.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from datetime import date

from attrs import frozen

from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import PartitionStamp
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier
from di_effect_data.io.storage.lakehouse.dataset import require_namespace
from di_effect_data.io.storage.lakehouse.export import ManifestRevision
from di_effect_data.io.storage.lakehouse.export import exported_day_stamp
from di_effect_data.io.storage.lakehouse.export import lake_export_manifest

# ============================================================================
# Types and Constants
# ============================================================================

HELD_REASONS: tuple[str, ...] = ("in_window", "not_exported", "source_changed", "lake_mismatch")

# ============================================================================
# Public API
# ============================================================================


@frozen
class PartitionRetirement:
    """Which held warehouse partitions may be deleted and which must be kept.

    Attributes:
        deletable: The days past the service window whose export is reconciled, in day order.
        held: The days kept, each with one of ``HELD_REASONS``, in day order.
    """

    deletable: tuple[date, ...]
    held: tuple[tuple[date, str], ...]


def retirable_partitions(
    connection: object,
    dataset: LakeDataset,
    *,
    through: date,
    held: Mapping[date, PartitionStamp],
    alias: str = "lake",
) -> PartitionRetirement:
    """Return the held warehouse partitions that may be deleted, and why the rest are held.

    ``through`` is the last day past the service window: a partition on or before it is past the
    window, and a later day is still in the window. A day is retirable only when the export
    manifest holds a revision for it, its warehouse stamp equals the latest revision's stamp,
    and its lake rows still stamp as that revision.

    Raises:
        LakeError: The declaration is not in the ``curated`` namespace or the catalog holds no
            export manifest.
    """
    require_namespace(dataset, "curated")
    alias = plain_identifier(alias, field="alias")
    latest = _latest_revisions(lake_export_manifest(connection, dataset, alias=alias))
    deletable: list[date] = []
    kept: list[tuple[date, str]] = []
    for day in sorted(held):
        reason = _hold_reason(connection, dataset, day, held[day], latest, through, alias)
        if reason is None:
            deletable.append(day)
        else:
            kept.append((day, reason))
    return PartitionRetirement(deletable=tuple(deletable), held=tuple(kept))


# ============================================================================
# Private Helpers
# ============================================================================


def _latest_revisions(revisions: Sequence[ManifestRevision]) -> dict[date, ManifestRevision]:
    latest: dict[date, ManifestRevision] = {}
    for revision in revisions:
        current = latest.get(revision.partition_day)
        if current is None or revision.revision > current.revision:
            latest[revision.partition_day] = revision
    return latest


def _hold_reason(
    connection: object,
    dataset: LakeDataset,
    day: date,
    stamp: PartitionStamp,
    latest: Mapping[date, ManifestRevision],
    through: date,
    alias: str,
) -> str | None:
    if day > through:
        return "in_window"
    revision = latest.get(day)
    if revision is None:
        return "not_exported"
    if stamp != revision.stamp():
        return "source_changed"
    if exported_day_stamp(connection, dataset, day, alias=alias) != revision.stamp():
        return "lake_mismatch"
    return None

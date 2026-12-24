"""Retirement of exported warehouse partitions.

Responsibility: Decide which held warehouse partitions past the service window may be deleted
after their export to the lake and the reconciliation of their stamps with the export manifest,
and drop the retirable days in the warehouse.
Usage: Call ``retirable_partitions`` with each held partition's stamp and the last day past the
service window to take the decision, or ``retire_exported_partitions`` with the warehouse to stamp
its held days, take the decision and drop the retirable days.
Boundary: Does not write the lake; the warehouse drop is the warehouse connector's.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from datetime import date
from typing import Literal
from typing import Protocol

from attrs import frozen

from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import PartitionStamp
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier
from di_effect_data.io.storage.lakehouse.dataset import require_namespace
from di_effect_data.io.storage.lakehouse.export import DaySource
from di_effect_data.io.storage.lakehouse.export import ManifestRevision
from di_effect_data.io.storage.lakehouse.export import exported_day_stamp
from di_effect_data.io.storage.lakehouse.export import lake_export_manifest
from di_effect_data.io.storage.lakehouse.export import source_day_stamp

# ============================================================================
# Types and Constants
# ============================================================================

HoldReason = Literal["in_window", "not_exported", "source_changed", "lake_mismatch"]


class RetirableWarehouse(DaySource, Protocol):
    """A warehouse whose exported partitions past the service window may be dropped."""

    def partitions(self, dataset: LakeDataset, through: date) -> Sequence[date]:
        """Return the days the warehouse holds rows for, up to and including ``through``."""
        ...

    def drop_day(self, dataset: LakeDataset, day: date) -> None:
        """Delete one day's rows and raise if any rows remain for the day."""
        ...


# ============================================================================
# Public API
# ============================================================================


@frozen
class PartitionRetirement:
    """Which held warehouse partitions may be deleted and which must be kept.

    Attributes:
        deletable: The days past the service window whose export is reconciled, in day order.
        held: The days kept with the reason they are held, in day order.
    """

    deletable: tuple[date, ...]
    held: tuple[tuple[date, HoldReason], ...]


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
    window, and a later day is still in the window. A day inside the window is held as
    ``in_window`` whatever the manifest says. Any other day is retirable only when the export
    manifest holds a revision for it, its warehouse stamp equals the latest revision's stamp,
    and its lake rows still stamp as that revision.

    Raises:
        LakeError: The declaration is not in the ``curated`` namespace, or a held partition is
            past the window and the catalog holds no export manifest.
        ValueError: The alias is not a plain identifier.
    """
    require_namespace(dataset, "curated")
    alias = plain_identifier(alias, field="alias")
    latest: dict[date, ManifestRevision] | None = None
    deletable: list[date] = []
    kept: list[tuple[date, HoldReason]] = []
    for day in sorted(held):
        if day > through:
            kept.append((day, "in_window"))
            continue
        if latest is None:
            latest = _latest_revisions(lake_export_manifest(connection, dataset, alias=alias))
        reason = _hold_reason(connection, dataset, day, held[day], latest, alias)
        if reason is None:
            deletable.append(day)
        else:
            kept.append((day, reason))
    return PartitionRetirement(deletable=tuple(deletable), held=tuple(kept))


def retire_exported_partitions(
    connection: object,
    dataset: LakeDataset,
    warehouse: RetirableWarehouse,
    *,
    through: date,
    alias: str = "lake",
) -> PartitionRetirement:
    """Drop the warehouse partitions past the service window that ``retirable_partitions`` marks.

    Every day the warehouse holds is stamped from its rows and passed to the decision. Each
    deletable day is stamped again just before its drop; a day whose rows changed since the
    decision read their stamp is held as ``source_changed`` and kept. The returned ``deletable``
    days are the days dropped, and ``held`` lists every other day with its reason.

    Raises:
        LakeError: The declaration is not in the ``curated`` namespace; a held partition is past
            the window and the catalog holds no export manifest; a warehouse day returned rows
            outside the day or rows the lake cannot encode; a drop leaves rows behind. A drop that
            raises leaves the earlier dropped days dropped.
        ValueError: The alias is not a plain identifier.
    """
    require_namespace(dataset, "curated")
    alias = plain_identifier(alias, field="alias")
    held = {
        day: source_day_stamp(connection, dataset, warehouse, day)
        for day in sorted(set(warehouse.partitions(dataset, date.max)))
    }
    decision = retirable_partitions(connection, dataset, through=through, held=held, alias=alias)
    dropped: list[date] = []
    kept = list(decision.held)
    for day in decision.deletable:
        if source_day_stamp(connection, dataset, warehouse, day) != held[day]:
            kept.append((day, "source_changed"))
            continue
        warehouse.drop_day(dataset, day)
        dropped.append(day)
    return PartitionRetirement(deletable=tuple(dropped), held=tuple(sorted(kept)))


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
    alias: str,
) -> HoldReason | None:
    revision = latest.get(day)
    if revision is None:
        return "not_exported"
    if stamp != revision.stamp():
        return "source_changed"
    if exported_day_stamp(connection, dataset, day, alias=alias) != revision.stamp():
        return "lake_mismatch"
    return None

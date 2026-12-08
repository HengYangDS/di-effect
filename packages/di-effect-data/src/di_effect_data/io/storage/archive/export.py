"""Archive-lake export.

Responsibility: Copy a warehouse dataset's closed partitions into the archive, publishing a
partition only after a second engine has recomputed the warehouse's own digest over its file.
Usage: Call ``export_archive`` with a declaration, an ``ArchiveSource`` and the archive root, once
a day or to catch up.
Boundary: No warehouse dialect (that is the source's); never rewrites a published partition.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import shutil
import tempfile
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Protocol

from attrs import evolve
from attrs import frozen

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.dataset import PartitionDigest
from di_effect_data.io.storage.archive.encoding import duckdb_digest
from di_effect_data.io.storage.archive.layout import MANIFEST
from di_effect_data.io.storage.archive.layout import PART_FILE
from di_effect_data.io.storage.archive.layout import STAGING
from di_effect_data.io.storage.archive.layout import hold_dataset
from di_effect_data.io.storage.archive.layout import partition_name
from di_effect_data.io.storage.archive.manifest import ArchiveManifest
from di_effect_data.io.storage.archive.manifest import PartitionEntry
from di_effect_data.io.storage.archive.manifest import PartitionFile
from di_effect_data.io.storage.archive.manifest import check_manifest
from di_effect_data.io.storage.archive.manifest import empty_manifest
from di_effect_data.io.storage.archive.manifest import read_manifest
from di_effect_data.io.storage.archive.manifest import write_manifest
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_PYARROW

# ============================================================================
# Types and Constants
# ============================================================================

_PYARROW = data_runtime_optional_dependency(DEPENDENCY_PYARROW)


class ArchiveSource(Protocol):
    """A warehouse the archive copies from.

    A source renders encoding v1 in its own dialect, so the digest it reports is the warehouse's
    own account of a partition, computed where the data lives.
    """

    def describe(self) -> Mapping[str, str]:
        """Return the engine and version the manifest records."""
        ...

    def partitions(self, dataset: ArchiveDataset, through: date) -> Sequence[date]:
        """Return the days the warehouse holds rows for, up to and including ``through``."""
        ...

    def digest(self, dataset: ArchiveDataset, day: date) -> PartitionDigest:
        """Return the warehouse's digest of one day, refusing one whose order is not a key."""
        ...

    def fetch(self, dataset: ArchiveDataset, day: date) -> object:
        """Return one day's rows as an Arrow table with the declaration's schema."""
        ...


@frozen
class ArchiveExport:
    """What one export did.

    Attributes:
        published: The days it published.
        unchanged: The days it found already published with the warehouse's current digest.
    """

    published: tuple[date, ...]
    unchanged: tuple[date, ...]


# ============================================================================
# Public API
# ============================================================================


def export_archive(
    dataset: ArchiveDataset,
    source: ArchiveSource,
    root: Path | str,
    *,
    through: date,
    days: Sequence[date] | None = None,
) -> ArchiveExport:
    """Export closed partitions of a warehouse dataset into the archive.

    Every chosen day is staged and verified before any is published, so a failure leaves the
    archive as it was. The manifest is replaced after the partitions it names are in place.

    Args:
        dataset: The dataset's declaration.
        source: The warehouse.
        root: The archive root; the dataset lives in ``<root>/<dataset name>``.
        through: The last day the warehouse has closed. No later day is exported.
        days: The days to export, each on or before ``through``; ``None`` exports every closed day
            the source holds and the manifest does not list.

    Raises:
        ArchiveError: The dataset is held by another writer; the manifest belongs to another
            declaration; a day's order is not a key; a staged file's digest differs from the
            warehouse's; or the warehouse changed a published day.
    """
    with hold_dataset(Path(root), dataset) as home:
        shutil.rmtree(home / STAGING, ignore_errors=True)
        manifest = read_manifest(home / MANIFEST)
        if manifest is None:
            manifest = empty_manifest(dataset, source.describe())
        check_manifest(manifest, dataset)
        chosen = _chosen_days(dataset, source, manifest, through=through, days=days)
        (home / STAGING).mkdir()
        staging = Path(tempfile.mkdtemp(dir=home / STAGING))
        staged: dict[date, tuple[Path, PartitionEntry]] = {}
        unchanged: list[date] = []
        try:
            for day in chosen:
                digest = source.digest(dataset, day)
                listed = manifest.partitions.get(day.isoformat())
                if listed is None:
                    staged[day] = _stage(dataset, source, day, digest, staging)
                elif listed.digest() == digest:
                    unchanged.append(day)
                else:
                    raise ArchiveError(
                        f"{dataset.name} {day.isoformat()}: the warehouse changed a published"
                        f" partition ({listed.digest()} listed, {digest} now); a published"
                        " partition is never rewritten"
                    )
            if staged:
                _publish(home, dataset, staged)
                write_manifest(
                    home / MANIFEST,
                    evolve(
                        manifest,
                        source=dict(source.describe()),
                        partitions={
                            **manifest.partitions,
                            **{day.isoformat(): entry for day, (_, entry) in staged.items()},
                        },
                    ),
                )
        finally:
            shutil.rmtree(home / STAGING, ignore_errors=True)
    return ArchiveExport(published=tuple(staged), unchanged=tuple(unchanged))


# ============================================================================
# Private Helpers
# ============================================================================


def _chosen_days(
    dataset: ArchiveDataset,
    source: ArchiveSource,
    manifest: ArchiveManifest,
    *,
    through: date,
    days: Sequence[date] | None,
) -> list[date]:
    """Return the days one export handles, in order."""
    if days is not None:
        late = [day.isoformat() for day in days if day > through]
        if late:
            raise ArchiveError(f"{dataset.name}: {late} are after {through.isoformat()}")
        return sorted(set(days))
    return sorted(
        {
            day
            for day in source.partitions(dataset, through)
            if day <= through and day.isoformat() not in manifest.partitions
        }
    )


def _stage(
    dataset: ArchiveDataset,
    source: ArchiveSource,
    day: date,
    digest: PartitionDigest,
    staging: Path,
) -> tuple[Path, PartitionEntry]:
    """Write one day under staging and verify its file against the warehouse's digest."""
    label = f"{dataset.name} {day.isoformat()}"
    if digest.rows == 0:
        raise ArchiveError(f"{label}: the warehouse holds no rows")
    table: DynamicValue = source.fetch(dataset, day)
    schema = dataset.arrow_schema()
    found: DynamicValue = getattr(table, "schema", None)
    if found is None or not found.equals(schema):
        raise ArchiveError(f"{label}: the source returned schema {found}, not {schema}")
    directory = staging / partition_name(dataset, day)
    directory.mkdir()
    path = directory / PART_FILE
    _parquet().write_table(table.replace_schema_metadata(None), path)
    verified = duckdb_digest(dataset, [path])
    if verified != digest:
        raise ArchiveError(
            f"{label}: the staged file reads as {verified}, the warehouse as {digest}"
        )
    entry = PartitionEntry(
        rows=digest.rows,
        watermark=digest.watermark,
        checksum=digest.checksum,
        files=(PartitionFile(path=PART_FILE, size=path.stat().st_size),),
    )
    return directory, entry


def _publish(
    home: Path,
    dataset: ArchiveDataset,
    staged: Mapping[date, tuple[Path, PartitionEntry]],
) -> None:
    """Move staged partitions into place, replacing what a crashed run left unlisted."""
    for day, (directory, _) in staged.items():
        target = home / partition_name(dataset, day)
        if target.exists():
            shutil.rmtree(target)
        directory.replace(target)


def _parquet() -> DynamicValue:
    """Return ``pyarrow.parquet``."""
    _PYARROW.require("di_effect_data.io.storage.archive")
    return importlib.import_module("pyarrow.parquet")

"""Archive-lake reconciliation.

Responsibility: Recompute every published partition with DuckDB, an engine other than the one that
wrote its files, and quarantine and unlist each partition that disagrees with the manifest.
Usage: Schedule ``reconcile_archive`` after the export; a report that is not clean fails the run.
A reader checks one listed partition with ``partition_finding`` before it trusts the files.
Boundary: Compares the archive with its manifest, not with the warehouse; repairs nothing itself
(the next export writes an unlisted day again).
"""

# ============================================================================
# Imports
# ============================================================================

import tempfile
from datetime import date
from pathlib import Path
from typing import Literal

from attrs import evolve
from attrs import frozen

from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.encoding import duckdb_digest
from di_effect_data.io.storage.archive.layout import MANIFEST
from di_effect_data.io.storage.archive.layout import QUARANTINE
from di_effect_data.io.storage.archive.layout import hold_dataset
from di_effect_data.io.storage.archive.layout import partition_name
from di_effect_data.io.storage.archive.manifest import PartitionEntry
from di_effect_data.io.storage.archive.manifest import check_manifest
from di_effect_data.io.storage.archive.manifest import entry_record
from di_effect_data.io.storage.archive.manifest import read_manifest
from di_effect_data.io.storage.archive.manifest import write_manifest
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping

# ============================================================================
# Types and Constants
# ============================================================================

type FindingKind = Literal["missing", "unreadable", "mismatch"]


@frozen
class ArchiveFinding:
    """One published partition that reconciliation could not vouch for.

    Attributes:
        day: The partition's day.
        kind: ``missing`` (a listed file is absent), ``unreadable`` (DuckDB cannot read or encode
            it) or ``mismatch`` (a size, the row count, the watermark or the checksum differs).
        detail: What was found, in one line.
    """

    day: date
    kind: FindingKind
    detail: str


@frozen
class ArchiveReconciliation:
    """What one reconciliation found.

    Attributes:
        checked: Every day the manifest listed when the reconciliation started.
        findings: The days it quarantined and removed from the manifest.
    """

    checked: tuple[date, ...]
    findings: tuple[ArchiveFinding, ...]

    @property
    def clean(self) -> bool:
        """Whether every listed partition agreed with the manifest."""
        return not self.findings


# ============================================================================
# Public API
# ============================================================================


def reconcile_archive(dataset: ArchiveDataset, root: Path | str) -> ArchiveReconciliation:
    """Check every published partition of a dataset against its manifest.

    A partition that disagrees is first removed from the manifest, so no reader trusts it, and then
    moved to ``_quarantine/`` beside a ``finding.json``. Every other partition stays in place.

    Raises:
        ArchiveError: The dataset is held by another writer, has no manifest, or its manifest
            belongs to another declaration.
    """
    with hold_dataset(Path(root), dataset) as home:
        manifest = read_manifest(home / MANIFEST)
        if manifest is None:
            raise ArchiveError(
                f"{dataset.name}: no manifest under the archive root; nothing has been exported"
                " there, or the root is not the archive's"
            )
        check_manifest(manifest, dataset)
        listed = sorted(manifest.partitions.items())
        findings = [
            finding
            for key, entry in listed
            if (finding := partition_finding(dataset, Path(root), date.fromisoformat(key), entry))
            is not None
        ]
        if findings:
            reported = {finding.day.isoformat() for finding in findings}
            write_manifest(
                home / MANIFEST,
                evolve(
                    manifest,
                    partitions={key: entry for key, entry in listed if key not in reported},
                ),
            )
            for finding in findings:
                _quarantine(home, dataset, finding, manifest.partitions[finding.day.isoformat()])
    return ArchiveReconciliation(
        checked=tuple(date.fromisoformat(key) for key, _ in listed),
        findings=tuple(findings),
    )


def partition_finding(
    dataset: ArchiveDataset,
    root: Path,
    day: date,
    entry: PartitionEntry,
) -> ArchiveFinding | None:
    """Return what is wrong with one listed partition, or ``None`` when it agrees with its entry.

    This is the check reconciliation runs on every listed partition: each listed file is present at
    its listed size, and the digest DuckDB recomputes over the files equals the entry's.

    Args:
        dataset: The archived dataset's declaration.
        root: The archive root; the dataset lives in ``<root>/<dataset name>``.
        day: The partition's day.
        entry: What the manifest lists for that day.
    """
    directory = root / dataset.name / partition_name(dataset, day)
    absent = [item.path for item in entry.files if not (directory / item.path).is_file()]
    if absent:
        return ArchiveFinding(day=day, kind="missing", detail=f"absent: {', '.join(absent)}")
    resized = [
        f"{item.path} is {size} bytes, {item.size} listed"
        for item in entry.files
        if (size := (directory / item.path).stat().st_size) != item.size
    ]
    if resized:
        return ArchiveFinding(day=day, kind="mismatch", detail="; ".join(resized))
    try:
        found = duckdb_digest(dataset, [directory / item.path for item in entry.files])
    except ArchiveError as exc:
        return ArchiveFinding(day=day, kind="unreadable", detail=str(exc))
    listed = entry.digest()
    differences = [
        f"{name} {getattr(found, name)!r} found, {getattr(listed, name)!r} listed"
        for name in ("rows", "watermark", "checksum")
        if getattr(found, name) != getattr(listed, name)
    ]
    if differences:
        return ArchiveFinding(day=day, kind="mismatch", detail="; ".join(differences))
    return None


# ============================================================================
# Private Helpers
# ============================================================================


def _quarantine(
    home: Path,
    dataset: ArchiveDataset,
    finding: ArchiveFinding,
    entry: PartitionEntry,
) -> None:
    """Move a reported partition's files out of the published paths, beside the finding."""
    name = partition_name(dataset, finding.day)
    (home / QUARANTINE).mkdir(exist_ok=True)
    holder = Path(tempfile.mkdtemp(prefix=f"{name}.", dir=home / QUARANTINE))
    directory = home / name
    if directory.exists():
        directory.replace(holder / name)
    record = {
        "detail": finding.detail,
        "kind": finding.kind,
        "partition": finding.day.isoformat(),
        "replaced_entry": entry_record(entry),
    }
    write_json_mapping(holder / "finding.json", record)

"""Archive-lake handover verification.

Responsibility: Report whether a frozen archive dataset may be retired: its reconciliation is
clean and every listed file kept its inode and SHA-256 across the check.
Usage: Call ``verify_handover`` before retiring an archive dataset; a report that is not retirable
names the partitions that block it.
Boundary: Reads the archive only; writes, renames and deletes nothing; no warehouse access.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from hashlib import sha256
from pathlib import Path

from attrs import frozen

from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.layout import MANIFEST
from di_effect_data.io.storage.archive.layout import partition_name
from di_effect_data.io.storage.archive.manifest import read_manifest
from di_effect_data.io.storage.archive.reconcile import ArchiveReconciliation
from di_effect_data.io.storage.archive.reconcile import reconcile_archive

# ============================================================================
# Types and Constants
# ============================================================================

_CHUNK = 1 << 20


# ============================================================================
# Public API
# ============================================================================


@frozen
class ArchiveFileIdentity:
    """One listed partition file's identity at the moment it was read.

    Attributes:
        day: The partition's day.
        path: The file's path relative to the partition directory.
        inode: The file's inode number.
        sha256: The lowercase hex SHA-256 of the file's bytes.
    """

    day: date
    path: str
    inode: int
    sha256: str


@frozen
class ArchiveHandover:
    """What one handover check found.

    Attributes:
        reconciliation: The reconciliation the check ran between its two identity reads.
        files: Every listed file's identity after the reconciliation.
        files_unchanged: Whether every listed file kept its inode and SHA-256 across the check.
    """

    reconciliation: ArchiveReconciliation
    files: tuple[ArchiveFileIdentity, ...]
    files_unchanged: bool

    @property
    def retirable(self) -> bool:
        """Whether the dataset may be retired: reconciliation is clean and files are unchanged."""
        return self.reconciliation.clean and self.files_unchanged


def verify_handover(dataset: ArchiveDataset, root: Path | str) -> ArchiveHandover:
    """Report whether a frozen archive dataset may be retired, writing nothing.

    Every listed file's inode and SHA-256 are read before and after reconciliation. A missing
    file has no identity and is reported by reconciliation.

    Raises:
        ArchiveError: The dataset has no manifest, or its manifest belongs to another declaration.
    """
    before = _identities(dataset, Path(root))
    reconciliation = reconcile_archive(dataset, root)
    after = _identities(dataset, Path(root))
    return ArchiveHandover(
        reconciliation=reconciliation,
        files=after,
        files_unchanged=before == after,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _identities(dataset: ArchiveDataset, root: Path) -> tuple[ArchiveFileIdentity, ...]:
    home = root / dataset.name
    manifest = read_manifest(home / MANIFEST)
    if manifest is None:
        return ()
    identities = []
    for key, entry in sorted(manifest.partitions.items()):
        day = date.fromisoformat(key)
        directory = home / partition_name(dataset, day)
        for item in entry.files:
            file = directory / item.path
            if not file.is_file():
                continue
            identities.append(
                ArchiveFileIdentity(
                    day=day,
                    path=item.path,
                    inode=file.stat().st_ino,
                    sha256=_file_sha256(file),
                )
            )
    return tuple(identities)


def _file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()

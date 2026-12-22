"""Archive-lake handover verification.

Responsibility: Report whether a frozen archive dataset may be retired: its reconciliation is
clean and every listed file kept its inode and SHA-256 across the check.
Usage: Call ``verify_handover`` before retiring an archive dataset; a reconciliation finding names
the partition that blocks it.
Boundary: Reads the archive only; writes, renames and deletes nothing; no warehouse access.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from hashlib import sha256
from os import fstat
from pathlib import Path

from attrs import frozen

from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.layout import MANIFEST
from di_effect_data.io.storage.archive.layout import partition_name
from di_effect_data.io.storage.archive.manifest import ArchiveManifest
from di_effect_data.io.storage.archive.manifest import check_manifest
from di_effect_data.io.storage.archive.manifest import read_manifest
from di_effect_data.io.storage.archive.reconcile import ArchiveReconciliation
from di_effect_data.io.storage.archive.reconcile import reconcile_manifest

# ============================================================================
# Types and Constants
# ============================================================================

_CHUNK = 1 << 20

type _Listed = tuple[tuple[date, Path, str], ...]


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
        files: Every listed file present after the reconciliation, with its identity.
        files_unchanged: Whether every listed file and the manifest kept their inode and SHA-256
            across the check; a missing file makes this false.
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

    The manifest is read and checked once; every listed file's inode and SHA-256, and the
    manifest's, are read before and after the reconciliation of that manifest. A missing file has
    no identity, so the files count as changed and reconciliation reports the partition missing.

    Raises:
        ArchiveError: The dataset has no manifest, or its manifest belongs to another declaration.
    """
    root_path = Path(root)
    manifest_path = root_path / dataset.name / MANIFEST
    manifest = read_manifest(manifest_path)
    if manifest is None:
        raise ArchiveError(
            f"{dataset.name}: no manifest under the archive root; nothing has been exported"
            " there, or the root is not the archive's"
        )
    check_manifest(manifest, dataset)
    listed = _listed_files(dataset, manifest)
    manifest_before = _file_identity(manifest_path)
    before = _identities(root_path, listed)
    reconciliation = reconcile_manifest(dataset, root_path, manifest)
    after = _identities(root_path, listed)
    manifest_after = _file_identity(manifest_path)
    return ArchiveHandover(
        reconciliation=reconciliation,
        files=after,
        files_unchanged=(
            manifest_before is not None
            and manifest_before == manifest_after
            and len(after) == len(listed)
            and before == after
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _listed_files(dataset: ArchiveDataset, manifest: ArchiveManifest) -> _Listed:
    listed = []
    for key, entry in sorted(manifest.partitions.items()):
        day = date.fromisoformat(key)
        directory = Path(dataset.name) / partition_name(dataset, day)
        listed.extend((day, directory, item.path) for item in entry.files)
    return tuple(listed)


def _identities(root: Path, listed: _Listed) -> tuple[ArchiveFileIdentity, ...]:
    identities = []
    for day, directory, path in listed:
        identity = _file_identity(root / directory / path)
        if identity is None:
            continue
        identities.append(
            ArchiveFileIdentity(day=day, path=path, inode=identity[0], sha256=identity[1])
        )
    return tuple(identities)


def _file_identity(path: Path) -> tuple[int, str] | None:
    """Return the inode and SHA-256 of one open file, or ``None`` when it cannot be read."""
    try:
        with path.open("rb") as stream:
            inode = fstat(stream.fileno()).st_ino
            digest = sha256()
            while chunk := stream.read(_CHUNK):
                digest.update(chunk)
    except OSError:
        return None
    return inode, digest.hexdigest()

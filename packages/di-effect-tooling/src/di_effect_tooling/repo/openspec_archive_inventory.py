"""Inventory helpers for OpenSpec archive directories and residue.

Responsibility: enumerate canonical and legacy archive filesystem shapes.
Usage: imported by archive maintenance and reporting flows that need archive inventory.
Boundary: filesystem-only scans; no mutation, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo._openspec_archive_common import ARCHIVE_BUCKET_RE
from di_effect_tooling.repo._openspec_archive_common import CANONICAL_ARCHIVE_DIR_RE
from di_effect_tooling.repo._openspec_archive_common import LEGACY_ARCHIVE_CONTROL_NAMES
from di_effect_tooling.repo._openspec_archive_common import METADATA_NAME
from di_effect_tooling.repo._openspec_archive_common import PROPOSAL_NAME
from di_effect_tooling.repo._openspec_archive_common import TASKS_NAME
from di_effect_tooling.repo._openspec_archive_common import _is_legacy_archive_redirect
from di_effect_tooling.repo._openspec_archive_common import _repo_root_from_archive_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ArchiveChangeDir',
    'ArchiveSnapshot',
    'collect_archive_bucket_dirs',
    'collect_archive_change_dirs',
    'collect_canonical_archive_dirs',
    'collect_archive_snapshot',
    'collect_legacy_archive_redirect_files',
    'collect_legacy_flat_archive_files',
    'collect_noncanonical_archive_dirs',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class ArchiveChangeDir:
    """Preloaded archive change-folder inventory entry.

    Attributes:
        path (Path): Canonical archive change directory path.
        proposal_path (Path): Proposal markdown path under the change directory.
        tasks_path (Path): Tasks markdown path under the change directory.
        metadata_path (Path): Metadata file path under the change directory.
        markdown_files (Tuple[Path, ...]): Markdown files discovered under the change directory.
    """

    path: Path
    proposal_path: Path
    tasks_path: Path
    metadata_path: Path
    markdown_files: Tuple[Path, ...]


@frozen
class ArchiveSnapshot:
    """One read-only archive inventory snapshot.

    Attributes:
        archive_root (Path): Archive root that was scanned.
        repo_root (Path): Repository root associated with ``archive_root``.
        bucket_dirs (Tuple[Path, ...]): Legacy monthly bucket directories under the archive root.
        legacy_flat_files (Tuple[Path, ...]): Legacy flat markdown files under monthly buckets.
        legacy_redirect_files (Tuple[Path, ...]): Legacy redirect files preserved under buckets.
        change_dirs (Tuple[ArchiveChangeDir, ...]): Root-level archive change directories.
        canonical_change_dirs (Tuple[ArchiveChangeDir, ...]): Canonically named archive changes.
        noncanonical_change_dirs (Tuple[ArchiveChangeDir, ...]): Archive changes needing rename.
        text_by_path (Dict[Path, str]): Preloaded markdown text keyed by file path.
    """

    archive_root: Path
    repo_root: Path
    bucket_dirs: Tuple[Path, ...]
    legacy_flat_files: Tuple[Path, ...]
    legacy_redirect_files: Tuple[Path, ...]
    change_dirs: Tuple[ArchiveChangeDir, ...]
    canonical_change_dirs: Tuple[ArchiveChangeDir, ...]
    noncanonical_change_dirs: Tuple[ArchiveChangeDir, ...]
    text_by_path: Dict[Path, str]

    def text_for(self, path: Path) -> str:
        """Return preloaded text for one archive file path.

        Args:
            path (Path): Archive file path to resolve from the snapshot cache.

        Returns:
            str: Cached file text, or an empty string when the path was not preloaded.
        """
        return self.text_by_path.get(path, '')


# ============================================================================
# Public API
# ============================================================================


def collect_archive_snapshot(archive_root: Path) -> ArchiveSnapshot:
    """Return one preloaded archive snapshot for planning and cleanup flows.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        ArchiveSnapshot: One snapshot that reuses archive directory and text inventory.
    """
    repo_root = _repo_root_from_archive_root(archive_root)
    if not archive_root.is_dir():
        return _empty_archive_snapshot(archive_root, repo_root)

    return _collect_archive_snapshot(archive_root, repo_root)


def collect_legacy_flat_archive_files(archive_root: Path) -> List[Path]:
    """Return legacy flat archive markdown files.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Markdown files stored directly under legacy monthly buckets.
    """
    return list(collect_archive_snapshot(archive_root).legacy_flat_files)


def collect_legacy_archive_redirect_files(archive_root: Path) -> List[Path]:
    """Return legacy redirect files still living under monthly buckets.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Redirect markdown files created during prior normalization runs.
    """
    return list(collect_archive_snapshot(archive_root).legacy_redirect_files)


def collect_archive_bucket_dirs(archive_root: Path) -> List[Path]:
    """Return legacy monthly archive bucket directories.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Legacy bucket directories named like ``YYYY-MM``.
    """
    return list(collect_archive_snapshot(archive_root).bucket_dirs)


def collect_archive_change_dirs(archive_root: Path) -> List[Path]:
    """Return archive change directories stored directly under archive root.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Root-level archive directories excluding legacy monthly buckets.
    """
    return [entry.path for entry in collect_archive_snapshot(archive_root).change_dirs]


def collect_canonical_archive_dirs(archive_root: Path) -> List[Path]:
    """Return canonical archive directories.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Canonical archive directories named like ``YYYY-MM-DD-slug``.
    """
    return [entry.path for entry in collect_archive_snapshot(archive_root).canonical_change_dirs]


def collect_noncanonical_archive_dirs(archive_root: Path) -> List[Path]:
    """Return root-level archive directories whose names are not canonical.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Root-level archive directories that do not match ``YYYY-MM-DD-slug``.
    """
    return [entry.path for entry in collect_archive_snapshot(archive_root).noncanonical_change_dirs]


# ============================================================================
# Private Helpers
# ============================================================================


def _empty_archive_snapshot(archive_root: Path, repo_root: Path) -> ArchiveSnapshot:
    """Return an empty archive snapshot for a missing archive root.

    Args:
        archive_root (Path): Archive root directory to report.
        repo_root (Path): Repository root associated with the archive.

    Returns:
        ArchiveSnapshot: Empty snapshot with stable tuple fields.
    """
    return ArchiveSnapshot(
        archive_root=archive_root,
        repo_root=repo_root,
        bucket_dirs=(),
        legacy_flat_files=(),
        legacy_redirect_files=(),
        change_dirs=(),
        canonical_change_dirs=(),
        noncanonical_change_dirs=(),
        text_by_path={},
    )


def _collect_archive_snapshot(archive_root: Path, repo_root: Path) -> ArchiveSnapshot:
    """Return a populated archive snapshot from one archive root scan.

    Args:
        archive_root (Path): Archive root directory to inspect.
        repo_root (Path): Repository root associated with the archive.

    Returns:
        ArchiveSnapshot: Populated archive snapshot.
    """
    bucket_dirs: List[Path] = []
    legacy_flat_files: List[Path] = []
    legacy_redirect_files: List[Path] = []
    change_dirs: List[ArchiveChangeDir] = []
    canonical_change_dirs: List[ArchiveChangeDir] = []
    noncanonical_change_dirs: List[ArchiveChangeDir] = []
    text_by_path: Dict[Path, str] = {}

    for child in sorted(archive_root.iterdir()):
        if not child.is_dir():
            continue
        if ARCHIVE_BUCKET_RE.match(child.name):
            bucket_dirs.append(child)
            legacy_files, redirect_files = _collect_bucket_snapshot(child, text_by_path)
            legacy_flat_files.extend(legacy_files)
            legacy_redirect_files.extend(redirect_files)
            continue
        change_dir = _collect_change_dir_snapshot(child, text_by_path)
        change_dirs.append(change_dir)
        if CANONICAL_ARCHIVE_DIR_RE.match(child.name):
            canonical_change_dirs.append(change_dir)
            continue
        noncanonical_change_dirs.append(change_dir)

    return ArchiveSnapshot(
        archive_root=archive_root,
        repo_root=repo_root,
        bucket_dirs=tuple(bucket_dirs),
        legacy_flat_files=tuple(legacy_flat_files),
        legacy_redirect_files=tuple(legacy_redirect_files),
        change_dirs=tuple(change_dirs),
        canonical_change_dirs=tuple(canonical_change_dirs),
        noncanonical_change_dirs=tuple(noncanonical_change_dirs),
        text_by_path=text_by_path,
    )


def _collect_bucket_snapshot(
    bucket_dir: Path,
    text_by_path: Dict[Path, str],
) -> Tuple[List[Path], List[Path]]:
    """Return one legacy bucket inventory slice.

    Args:
        bucket_dir (Path): Legacy monthly archive bucket directory.
        text_by_path (Dict[Path, str]): Shared text cache to populate.

    Returns:
        Tuple[List[Path], List[Path]]: Flat markdown files and redirect files.
    """
    legacy_flat_files: List[Path] = []
    legacy_redirect_files: List[Path] = []
    for path in sorted(bucket_dir.rglob('*.md')):
        if not path.is_file() or path.name in LEGACY_ARCHIVE_CONTROL_NAMES:
            continue
        if path.parent != bucket_dir:
            continue
        text = _read_archive_text(path, text_by_path)
        legacy_flat_files.append(path)
        if _is_legacy_archive_redirect(text):
            legacy_redirect_files.append(path)
    return legacy_flat_files, legacy_redirect_files


def _collect_change_dir_snapshot(
    change_dir: Path,
    text_by_path: Dict[Path, str],
) -> ArchiveChangeDir:
    """Return one archive change-directory inventory entry.

    Args:
        change_dir (Path): Archive change directory to inspect.
        text_by_path (Dict[Path, str]): Shared text cache to populate.

    Returns:
        ArchiveChangeDir: Preloaded archive change directory entry.
    """
    proposal_path = change_dir / PROPOSAL_NAME
    tasks_path = change_dir / TASKS_NAME
    metadata_path = change_dir / METADATA_NAME
    markdown_files: List[Path] = []
    for path in sorted(change_dir.rglob('*.md')):
        if not path.is_file():
            continue
        markdown_files.append(path)
        _read_archive_text(path, text_by_path)
    if metadata_path.is_file():
        _read_archive_text(metadata_path, text_by_path)
    return ArchiveChangeDir(
        path=change_dir,
        proposal_path=proposal_path,
        tasks_path=tasks_path,
        metadata_path=metadata_path,
        markdown_files=tuple(markdown_files),
    )


def _read_archive_text(path: Path, text_by_path: Dict[Path, str]) -> str:
    """Return cached archive text for one path, loading it on first access.

    Args:
        path (Path): Archive file path to read.
        text_by_path (Dict[Path, str]): Shared text cache.

    Returns:
        str: File content decoded with archive-compatible defaults.
    """
    cached = text_by_path.get(path)
    if cached is not None:
        return cached
    text = read_text(path, encoding='utf-8-sig', errors='replace')
    text_by_path[path] = text
    return text

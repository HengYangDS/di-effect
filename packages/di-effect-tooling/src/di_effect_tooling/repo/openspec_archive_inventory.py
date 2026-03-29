"""Inventory helpers for OpenSpec archive directories and residue.

Responsibility: enumerate canonical and legacy archive filesystem shapes.
Usage: imported by archive maintenance and reporting flows that need archive inventory.
Boundary: filesystem-only scans; no mutation, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo._openspec_archive_common import ARCHIVE_BUCKET_RE
from di_effect_tooling.repo._openspec_archive_common import CANONICAL_ARCHIVE_DIR_RE
from di_effect_tooling.repo._openspec_archive_common import LEGACY_ARCHIVE_CONTROL_NAMES
from di_effect_tooling.repo._openspec_archive_common import LEGACY_BUCKET_DEPTH
from di_effect_tooling.repo._openspec_archive_common import _is_legacy_archive_redirect

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_archive_bucket_dirs',
    'collect_archive_change_dirs',
    'collect_canonical_archive_dirs',
    'collect_legacy_archive_redirect_files',
    'collect_legacy_flat_archive_files',
    'collect_noncanonical_archive_dirs',
]

# ============================================================================
# Public API
# ============================================================================


def collect_legacy_flat_archive_files(archive_root: Path) -> List[Path]:
    """Return legacy flat archive markdown files.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Markdown files stored directly under legacy monthly buckets.
    """
    if not archive_root.is_dir():
        return []
    files: List[Path] = []
    for path in sorted(archive_root.rglob('*.md')):
        if not path.is_file():
            continue
        if path.name in LEGACY_ARCHIVE_CONTROL_NAMES:
            continue
        rel = path.relative_to(archive_root)
        if len(rel.parts) != LEGACY_BUCKET_DEPTH:
            continue
        if not ARCHIVE_BUCKET_RE.match(rel.parts[0]):
            continue
        files.append(path)
    return files


def collect_legacy_archive_redirect_files(archive_root: Path) -> List[Path]:
    """Return legacy redirect files still living under monthly buckets.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Redirect markdown files created during prior normalization runs.
    """
    redirects: List[Path] = []
    for path in collect_legacy_flat_archive_files(archive_root):
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        if _is_legacy_archive_redirect(text):
            redirects.append(path)
    return redirects


def collect_archive_bucket_dirs(archive_root: Path) -> List[Path]:
    """Return legacy monthly archive bucket directories.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Legacy bucket directories named like ``YYYY-MM``.
    """
    if not archive_root.is_dir():
        return []
    buckets: List[Path] = []
    for child in sorted(archive_root.iterdir()):
        if child.is_dir() and ARCHIVE_BUCKET_RE.match(child.name):
            buckets.append(child)
    return buckets


def collect_archive_change_dirs(archive_root: Path) -> List[Path]:
    """Return archive change directories stored directly under archive root.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Root-level archive directories excluding legacy monthly buckets.
    """
    if not archive_root.is_dir():
        return []
    folders: List[Path] = []
    for child in sorted(archive_root.iterdir()):
        if not child.is_dir():
            continue
        if ARCHIVE_BUCKET_RE.match(child.name):
            continue
        folders.append(child)
    return folders


def collect_canonical_archive_dirs(archive_root: Path) -> List[Path]:
    """Return canonical archive directories.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Canonical archive directories named like ``YYYY-MM-DD-slug``.
    """
    return [
        folder
        for folder in collect_archive_change_dirs(archive_root)
        if CANONICAL_ARCHIVE_DIR_RE.match(folder.name)
    ]


def collect_noncanonical_archive_dirs(archive_root: Path) -> List[Path]:
    """Return root-level archive directories whose names are not canonical.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Root-level archive directories that do not match ``YYYY-MM-DD-slug``.
    """
    return [
        folder
        for folder in collect_archive_change_dirs(archive_root)
        if not CANONICAL_ARCHIVE_DIR_RE.match(folder.name)
    ]

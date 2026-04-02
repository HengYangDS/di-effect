"""Repo-local OpenSpec workspace consistency helpers.

Responsibility: derive active/archive lifecycle overlap and pending workspace mutations.
Usage: import from OpenSpec completeness checks and targeted tests.
Boundary: local filesystem and read-only git inspection only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.openspec_change.surface import active_change_dirs
from di_effect_tooling.repo.openspec_change.surface import archived_change_dirs
from di_effect_tooling.repo.openspec_change.surface import normalize_changed_paths

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecLifecycleSlugOverlap',
    'OpenSpecWorkspaceConsistency',
    'read_openspec_workspace_consistency',
]

# ============================================================================
# Types and Constants
# ============================================================================

_ARCHIVE_SLUG_RE = re.compile(r'^\d{4}-\d{2}-\d{2}-(?P<slug>.+)$')
_ACTIVE_PREFIX = 'openspec/changes/'
_ARCHIVE_PREFIX = 'openspec/changes/archive/'
_CHANGE_CONTROL_NAMES = {'README.md', 'archive', 'template.md'}
_MIN_CHANGE_PATH_SEGMENTS = 2


@frozen
class OpenSpecLifecycleSlugOverlap:
    """Duplicate lifecycle slug found in active and archived change roots.

    Attributes:
        slug (str): Shared change slug.
        active_path (str): Active lifecycle folder path.
        archived_path (str): Archived lifecycle folder path.
    """

    slug: str
    active_path: str
    archived_path: str


@frozen
class OpenSpecWorkspaceConsistency:
    """Repo-local OpenSpec workspace consistency facts.

    Attributes:
        active_change_dirs (Tuple[str, ...]): Active change folder paths.
        archived_change_dirs (Tuple[str, ...]): Archived change folder paths.
        duplicate_lifecycle_slugs (Tuple[OpenSpecLifecycleSlugOverlap, ...]):
            Duplicate slug overlap records.
        pending_lifecycle_paths (Tuple[str, ...]): Pending changed paths under the lifecycle root.
    """

    active_change_dirs: Tuple[str, ...]
    archived_change_dirs: Tuple[str, ...]
    duplicate_lifecycle_slugs: Tuple[OpenSpecLifecycleSlugOverlap, ...]
    pending_lifecycle_paths: Tuple[str, ...]

    @property
    def has_active_changes(self) -> bool:
        """Return whether any active change directories exist.

        Returns:
            bool: True when active change folders exist.
        """
        return bool(self.active_change_dirs)

    @property
    def has_duplicate_lifecycle_slugs(self) -> bool:
        """Return whether any active/archive duplicate slugs exist.

        Returns:
            bool: True when duplicate lifecycle slugs exist.
        """
        return bool(self.duplicate_lifecycle_slugs)

    @property
    def has_pending_lifecycle_mutations(self) -> bool:
        """Return whether the workspace still has pending lifecycle mutations.

        Returns:
            bool: True when lifecycle-root paths are pending in git state.
        """
        return bool(self.pending_lifecycle_paths)

    @property
    def is_post_archive_closeout_pending(self) -> bool:
        """Return whether the workspace looks like post-archive, pre-commit closeout.

        Returns:
            bool: True when active change folders are empty but lifecycle mutations are pending.
        """
        return not self.has_active_changes and self.has_pending_lifecycle_mutations


# ============================================================================
# Public API
# ============================================================================


def read_openspec_workspace_consistency(root: Path) -> OpenSpecWorkspaceConsistency:
    """Return repo-local OpenSpec workspace consistency facts.

    Args:
        root (Path): Repository root.

    Returns:
        OpenSpecWorkspaceConsistency: Derived workspace consistency facts.
    """
    active_dirs = tuple(_relative_dir(root, folder) for folder in active_change_dirs(root))
    archive_dirs = tuple(_relative_dir(root, folder) for folder in archived_change_dirs(root))
    changed_paths = git_changed_files(root, None, None, include_untracked=True) or []
    return OpenSpecWorkspaceConsistency(
        active_change_dirs=active_dirs,
        archived_change_dirs=archive_dirs,
        duplicate_lifecycle_slugs=_duplicate_lifecycle_slugs(active_dirs, archive_dirs),
        pending_lifecycle_paths=_pending_lifecycle_paths(changed_paths),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _relative_dir(root: Path, folder: Path) -> str:
    """Return one repo-relative folder path with slash normalization.

    Args:
        root (Path): Repository root.
        folder (Path): Folder path under the repo.

    Returns:
        str: Slash-normalized repo-relative folder path.
    """
    return folder.relative_to(root).as_posix()


def _duplicate_lifecycle_slugs(
    active_dirs: Iterable[str],
    archive_dirs: Iterable[str],
) -> Tuple[OpenSpecLifecycleSlugOverlap, ...]:
    """Return duplicate change slugs shared across active and archived lifecycle roots.

    Args:
        active_dirs (Iterable[str]): Active change folder paths.
        archive_dirs (Iterable[str]): Archived change folder paths.

    Returns:
        Tuple[OpenSpecLifecycleSlugOverlap, ...]: Stable duplicate slug records.
    """
    active_by_slug = {Path(path).name: path for path in active_dirs}
    archive_by_slug = {}
    for path in archive_dirs:
        slug = _archive_slug(Path(path).name)
        if slug and slug not in archive_by_slug:
            archive_by_slug[slug] = path
    duplicates = []
    for slug in sorted(set(active_by_slug) & set(archive_by_slug)):
        duplicates.append(
            OpenSpecLifecycleSlugOverlap(
                slug=slug,
                active_path=_display_dir(active_by_slug[slug]),
                archived_path=_display_dir(archive_by_slug[slug]),
            )
        )
    return tuple(duplicates)


def _archive_slug(dirname: str) -> str:
    """Return the canonical change slug derived from one archive directory name.

    Args:
        dirname (str): Archive directory name.

    Returns:
        str: Canonical change slug, or the original directory name when no date prefix exists.
    """
    match = _ARCHIVE_SLUG_RE.match(str(dirname or ''))
    if match:
        return str(match.group('slug'))
    return str(dirname or '').strip()


def _display_dir(path: str) -> str:
    """Return one directory-like path with a trailing slash.

    Args:
        path (str): Repo-relative folder path.

    Returns:
        str: Repo-relative folder path with a trailing slash.
    """
    normalized = str(path or '').rstrip('/')
    return normalized + '/' if normalized else ''


def _pending_lifecycle_paths(paths: Iterable[str]) -> Tuple[str, ...]:
    """Return pending repo-relative paths that still touch OpenSpec lifecycle locations.

    Args:
        paths (Iterable[str]): Candidate repo-relative changed paths.

    Returns:
        Tuple[str, ...]: Stable slash-normalized lifecycle paths.
    """
    pending = []
    seen = set()
    for path in normalize_changed_paths(paths):
        if not _is_pending_lifecycle_path(path) or path in seen:
            continue
        seen.add(path)
        pending.append(path)
    return tuple(pending)


def _is_pending_lifecycle_path(path: str) -> bool:
    """Return whether one changed path still represents lifecycle-root mutation.

    Args:
        path (str): Normalized repo-relative changed path.

    Returns:
        bool: True when the path represents one active/archive lifecycle mutation.
    """
    if path.startswith(_ARCHIVE_PREFIX):
        archive_parts = path[len(_ARCHIVE_PREFIX) :].split('/')
        return len(archive_parts) >= _MIN_CHANGE_PATH_SEGMENTS and bool(
            _archive_slug(archive_parts[0])
        )
    if not path.startswith(_ACTIVE_PREFIX):
        return False
    parts = path[len(_ACTIVE_PREFIX) :].split('/')
    return len(parts) >= _MIN_CHANGE_PATH_SEGMENTS and parts[0] not in _CHANGE_CONTROL_NAMES

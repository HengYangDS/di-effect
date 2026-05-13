"""Repo-local OpenSpec workspace consistency owner.

Responsibility: define and derive workspace lifecycle overlap and pending-mutation facts.
Usage: import from OpenSpec completeness checks and owner-focused tests.
Boundary: workspace consistency only; changed-surface ownership stays in sibling `changed.py`.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.openspec_change.surface.changed import active_change_dirs
from di_effect_tooling.repo.openspec_change.surface.changed import archived_change_dirs
from di_effect_tooling.repo.openspec_change.surface.changed import normalize_changed_paths

# ============================================================================
# Types and Constants
# ============================================================================

_ARCHIVE_SLUG_RE = re.compile(r'^\d{4}-\d{2}-\d{2}-(?P<slug>.+)$')
_ACTIVE_PREFIX = 'openspec/changes/'
_ARCHIVE_PREFIX = 'openspec/changes/archive/'
_CHANGE_CONTROL_NAMES = {'README.md', 'archive', 'template.md'}
_MIN_CHANGE_PATH_SEGMENTS = 2

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecLifecycleSlugOverlap:
    """Duplicate lifecycle slug found in active and archived change roots."""

    slug: str
    active_path: str
    archived_path: str


@frozen
class OpenSpecWorkspaceConsistency:
    """Repo-local OpenSpec workspace consistency facts."""

    active_change_dirs: Tuple[str, ...]
    archived_change_dirs: Tuple[str, ...]
    duplicate_lifecycle_slugs: Tuple[OpenSpecLifecycleSlugOverlap, ...]
    pending_lifecycle_paths: Tuple[str, ...]

    @property
    def has_active_changes(self) -> bool:
        """Return whether any active change directories exist."""
        return bool(self.active_change_dirs)

    @property
    def has_duplicate_lifecycle_slugs(self) -> bool:
        """Return whether any active/archive duplicate slugs exist."""
        return bool(self.duplicate_lifecycle_slugs)

    @property
    def has_pending_lifecycle_mutations(self) -> bool:
        """Return whether the workspace still has pending lifecycle mutations."""
        return bool(self.pending_lifecycle_paths)

    @property
    def is_post_archive_closeout_pending(self) -> bool:
        """Return whether the workspace looks like post-archive, pre-commit closeout."""
        return not self.has_active_changes and self.has_pending_lifecycle_mutations


def read_openspec_workspace_consistency(root: Path) -> OpenSpecWorkspaceConsistency:
    """Return repo-local OpenSpec workspace consistency facts."""
    active_dirs = tuple(_relative_dir(root, folder) for folder in active_change_dirs(root))
    archive_dirs = tuple(_relative_dir(root, folder) for folder in archived_change_dirs(root))
    changed_paths = (
        git_changed_files(
            root,
            None,
            None,
            include_untracked=True,
            allow_bound_scope=False,
        )
        or []
    )
    return OpenSpecWorkspaceConsistency(
        active_change_dirs=active_dirs,
        archived_change_dirs=archive_dirs,
        duplicate_lifecycle_slugs=_duplicate_lifecycle_slugs(active_dirs, archive_dirs),
        pending_lifecycle_paths=_pending_lifecycle_paths(changed_paths),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _duplicate_lifecycle_slugs(
    active_dirs: Iterable[str],
    archive_dirs: Iterable[str],
) -> Tuple[OpenSpecLifecycleSlugOverlap, ...]:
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
    match = _ARCHIVE_SLUG_RE.match(str(dirname or ''))
    if match:
        return str(match.group('slug'))
    return str(dirname or '').strip()


def _display_dir(path: str) -> str:
    normalized = str(path or '').rstrip('/')
    return normalized + '/' if normalized else ''


def _pending_lifecycle_paths(paths: Iterable[str]) -> Tuple[str, ...]:
    pending = []
    seen = set()
    for path in normalize_changed_paths(paths):
        if not _is_pending_lifecycle_path(path) or path in seen:
            continue
        seen.add(path)
        pending.append(path)
    return tuple(pending)


def _is_pending_lifecycle_path(path: str) -> bool:
    if path.startswith(_ARCHIVE_PREFIX):
        archive_parts = path[len(_ARCHIVE_PREFIX) :].split('/')
        return len(archive_parts) >= _MIN_CHANGE_PATH_SEGMENTS and bool(
            _archive_slug(archive_parts[0])
        )
    if not path.startswith(_ACTIVE_PREFIX):
        return False
    parts = path[len(_ACTIVE_PREFIX) :].split('/')
    return len(parts) >= _MIN_CHANGE_PATH_SEGMENTS and parts[0] not in _CHANGE_CONTROL_NAMES


def _relative_dir(root: Path, folder: Path) -> str:
    return folder.relative_to(root).as_posix()

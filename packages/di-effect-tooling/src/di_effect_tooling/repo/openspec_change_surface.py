"""Shared OpenSpec change surface helpers.

Responsibility: Normalize changed repo paths and derive active/archived OpenSpec change signals.
Usage: Import from repo-local checks and routing/reporting surfaces.
Boundary: Filesystem reads are limited to caller-provided repo roots.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_spec_validation import OPEN_SPEC_CONTROL_NAMES
from di_effect_tooling.repo.openspec_spec_validation import is_archive_openspec_path
from di_effect_tooling.repo.paths.strings import normalize_slash_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ACTIVE_CHANGE_STATE',
    'ARCHIVED_CHANGE_STATE',
    'ChangedRepoSurface',
    'active_change_dir_for_path',
    'active_change_dirs',
    'archived_change_dirs',
    'changed_active_change_dirs',
    'classify_changed_surface',
    'infer_repo_root_from_change_dir',
    'normalize_changed_paths',
]

# ============================================================================
# Types and Constants
# ============================================================================

ACTIVE_CHANGE_STATE = 'active'
ARCHIVED_CHANGE_STATE = 'archived'
_CHANGES_ROOT = Path('openspec/changes')
_ARCHIVE_DIRNAME = 'archive'
_ACTIVE_CHANGE_PREFIX = 'openspec/changes/'
_MINIMUM_CHANGE_PART_COUNT = 3


@frozen
class ChangedRepoSurface:
    """Derived change-surface classification for one changed path set.

    Attributes:
        normalized_paths (Tuple[str, ...]): Canonical repo-relative paths.
        spec_touched (bool): Whether any spec-governed path changed.
        code_touched (bool): Whether any code-governed path changed.
        active_change_dirs (Tuple[Path, ...]): Active change folders referenced by changed paths.
    """

    normalized_paths: Tuple[str, ...]
    spec_touched: bool
    code_touched: bool
    active_change_dirs: Tuple[Path, ...]


# ============================================================================
# Public API
# ============================================================================


def normalize_changed_paths(paths: Iterable[str]) -> Tuple[str, ...]:
    """Return normalized repo-relative paths with stable slash separators.

    Args:
        paths (Iterable[str]): Changed repo-relative paths.

    Returns:
        Tuple[str, ...]: Normalized nonblank paths.
    """
    normalized = []
    for path in paths:
        token = _normalize_changed_path(path)
        if token:
            normalized.append(token)
    return tuple(normalized)


def active_change_dirs(root: Path) -> Tuple[Path, ...]:
    """Return active OpenSpec change directories.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[Path, ...]: Active change folders under ``openspec/changes/``.
    """
    changes_root = root / _CHANGES_ROOT
    if not changes_root.is_dir():
        return ()
    folders = []
    for child in sorted(changes_root.iterdir()):
        if child.is_dir() and child.name != _ARCHIVE_DIRNAME:
            folders.append(child)
    return tuple(folders)


def archived_change_dirs(root: Path) -> Tuple[Path, ...]:
    """Return archived OpenSpec change directories.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[Path, ...]: Archived change folders under ``openspec/changes/archive/``.
    """
    archive_root = root / _CHANGES_ROOT / _ARCHIVE_DIRNAME
    if not archive_root.is_dir():
        return ()
    return tuple(child for child in sorted(archive_root.iterdir()) if child.is_dir())


def active_change_dir_for_path(root: Path, path: str) -> Optional[Path]:
    """Return the active change folder owning one repo-relative path.

    Args:
        root (Path): Repository root.
        path (str): Repo-relative path.

    Returns:
        Optional[Path]: Owning active change folder when the path belongs to one.
    """
    normalized = _normalize_changed_path(path)
    if not normalized.startswith(_ACTIVE_CHANGE_PREFIX):
        return None
    if is_archive_openspec_path(normalized):
        return None

    parts = normalized.split('/')
    if len(parts) < _MINIMUM_CHANGE_PART_COUNT or parts[2] in OPEN_SPEC_CONTROL_NAMES:
        return None

    folder = root / parts[0] / parts[1] / parts[2]
    return folder if folder.is_dir() else None


def changed_active_change_dirs(root: Path, paths: Iterable[str]) -> Tuple[Path, ...]:
    """Return active change folders referenced by the changed path set.

    Args:
        root (Path): Repository root.
        paths (Iterable[str]): Changed repo-relative paths.

    Returns:
        Tuple[Path, ...]: Ordered unique active change folders referenced by ``paths``.
    """
    folders = []
    seen = set()
    for path in paths:
        folder = active_change_dir_for_path(root, path)
        if folder is None:
            continue
        key = folder.as_posix()
        if key in seen:
            continue
        seen.add(key)
        folders.append(folder)
    return tuple(folders)


def infer_repo_root_from_change_dir(folder: Path) -> Path:
    """Infer repository root from a real or test change folder path.

    Args:
        folder (Path): Active change folder path.

    Returns:
        Path: Repository root candidate.
    """
    if folder.parent.name == _CHANGES_ROOT.name and folder.parent.parent.name == 'openspec':
        return folder.parent.parent.parent
    return folder.parent


def classify_changed_surface(
    root: Path,
    paths: Iterable[str],
    *,
    spec_prefixes: Iterable[str],
    code_prefixes: Iterable[str],
    ignored_prefixes: Iterable[str] = (),
) -> ChangedRepoSurface:
    """Classify one changed path set for spec-delta policy decisions.

    Args:
        root (Path): Repository root.
        paths (Iterable[str]): Changed repo-relative paths.
        spec_prefixes (Iterable[str]): Prefixes counted as spec-governed.
        code_prefixes (Iterable[str]): Prefixes counted as code-governed.
        ignored_prefixes (Iterable[str]): Code prefixes to ignore.

    Returns:
        ChangedRepoSurface: Derived change-surface facts.
    """
    normalized_paths = normalize_changed_paths(paths)
    return ChangedRepoSurface(
        normalized_paths=normalized_paths,
        spec_touched=_paths_have_prefix(normalized_paths, spec_prefixes),
        code_touched=_paths_have_prefix(
            normalized_paths,
            code_prefixes,
            ignore=ignored_prefixes,
        ),
        active_change_dirs=changed_active_change_dirs(root, normalized_paths),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_changed_path(path: str) -> str:
    """Return one normalized repo-relative path.

    Args:
        path (str): Candidate repo-relative path.

    Returns:
        str: Normalized path using forward slashes.
    """
    return normalize_slash_path(path).lstrip('./')


def _paths_have_prefix(
    paths: Iterable[str],
    prefixes: Iterable[str],
    *,
    ignore: Iterable[str] = (),
) -> bool:
    """Return whether any path matches the prefix set after ignores.

    Args:
        paths (Iterable[str]): Normalized repo-relative paths.
        prefixes (Iterable[str]): Candidate match prefixes.
        ignore (Iterable[str]): Prefixes to exclude before matching.

    Returns:
        bool: True when any remaining path matches ``prefixes``.
    """
    include_prefixes = tuple(prefix for prefix in prefixes if prefix)
    ignore_prefixes = tuple(prefix for prefix in ignore if prefix)
    if not include_prefixes:
        return False
    for path in paths:
        if ignore_prefixes and path.startswith(ignore_prefixes):
            continue
        if path.startswith(include_prefixes):
            return True
    return False

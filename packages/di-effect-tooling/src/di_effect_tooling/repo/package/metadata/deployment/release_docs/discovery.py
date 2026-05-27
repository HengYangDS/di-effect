"""Release-doc discovery helpers for package deployment metadata.

Responsibility: discover release-doc paths, versions, and package README targets.
Usage: import from sibling release-doc support modules only.
Boundary: path and version discovery only; no contract scanning or package-impact alignment.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

from .config import RELEASE_DOCS_ROOT
from .config import RELEASE_HUB_CURRENT_EXAMPLE_RE
from .config import TARGET_PATHS
from .config import VERSIONED_RELEASE_NOTES_GLOB
from .config import VERSIONED_RELEASE_NOTES_PATH_RE

# ============================================================================
# Private Helpers
# ============================================================================


def _tracked_package_readme_targets(root: Path) -> tuple[str, ...]:
    return _tracked_package_readme_targets_relative_to(root, base=root / RELEASE_DOCS_ROOT)


def _tracked_package_readme_targets_relative_to(root: Path, *, base: Path) -> tuple[str, ...]:
    release_docs_root = root / RELEASE_DOCS_ROOT
    if not release_docs_root.is_dir():
        return ()

    targets: list[str] = []
    packages_root = root / 'packages'
    if not packages_root.is_dir():
        return ()

    for readme in sorted(packages_root.glob('*/README.md')):
        rel_target = os.path.relpath(readme, base).replace('\\', '/')
        targets.append(rel_target)
    return tuple(targets)


def _versioned_release_notes_paths(root: Path) -> tuple[str, ...]:
    release_docs_root = root / RELEASE_DOCS_ROOT
    if not release_docs_root.is_dir():
        return ()

    rel_paths: list[str] = []
    for path in sorted(release_docs_root.glob(VERSIONED_RELEASE_NOTES_GLOB)):
        rel_paths.append(path.relative_to(root).as_posix())
    return tuple(rel_paths)


def _semver_key(version: str) -> tuple[int, int, int]:
    major, minor, patch = version.split('.')
    return (int(major), int(minor), int(patch))


def _target_paths(root: Path) -> tuple[str, ...]:
    release_notes = _versioned_release_notes_paths(root)
    return TARGET_PATHS + tuple(
        rel_path for rel_path in release_notes if rel_path not in TARGET_PATHS
    )


def _is_versioned_release_notes_path(rel_path: str) -> bool:
    return _version_from_release_notes_path(rel_path) is not None


def _version_from_release_notes_path(rel_path: str) -> str | None:
    match = VERSIONED_RELEASE_NOTES_PATH_RE.match(rel_path)
    if match is None:
        return None
    return match.group('version')


def _latest_versioned_release_notes_path(root: Path) -> str | None:
    notes_paths = _versioned_release_notes_paths(root)
    if not notes_paths:
        return None
    return max(
        notes_paths,
        key=lambda rel_path: _semver_key(_version_from_release_notes_path(rel_path) or '0.0.0'),
    )


def _latest_release_version(root: Path) -> str | None:
    latest_rel_path = _latest_versioned_release_notes_path(root)
    if latest_rel_path is None:
        return None
    return _version_from_release_notes_path(latest_rel_path)


def _extract_release_hub_current_example_target(text: str) -> str | None:
    match = RELEASE_HUB_CURRENT_EXAMPLE_RE.search(text)
    if match is None:
        return None
    return 'release-notes-v{}.md'.format(match.group('version'))

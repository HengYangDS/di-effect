"""Package-data payload selection helpers.

Responsibility: resolve package selections and tracked repository scope for payload scans.
Usage: import from sibling payload orchestration modules only.
Boundary: package selection and git-tracked path scope only; issue collection lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_tooling.repo.package.inventory.loading import collect_package_records_strict
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.runtime.changed_scope.resolution import control_plane_manifest_requested

# ============================================================================
# Types and Constants
# ============================================================================

_MIN_PACKAGE_PARTS = 2

# ============================================================================
# Public API
# ============================================================================


def collect_package_records(
    root: Path,
    *,
    package_dirs: Optional[Set[Path]] = None,
) -> List[PackageRecord]:
    """Return tracked package records with concrete module roots."""
    packages: List[PackageRecord] = []
    for package in collect_package_records_strict(root):
        if package_dirs is not None and package.directory not in package_dirs:
            continue
        if not package.module_path.is_dir():
            continue
        packages.append(package)
    return packages


def resolve_manifest_package_dirs(
    root: Path,
    *,
    packages_root: str,
    env_name: str = '',
    changed_files_fn: Callable[..., Optional[Sequence[str]]],
) -> Optional[Set[Path]]:
    """Return package directories touched by the current manifest scope."""
    if not _manifest_scope_requested(env_name):
        return None
    changed = changed_files_fn(root, base=None, head=None)
    if changed is None:
        return None
    return _resolve_changed_package_dirs(root, changed, packages_root=packages_root)


def resolve_tracked_repo_relpaths(
    root: Path,
    packages: Sequence[PackageRecord],
    *,
    packages_root: str,
    ls_files_fn: Callable[..., Optional[Sequence[Path]]],
) -> Optional[Set[str]]:
    """Return tracked repo-relative paths under the effective package selection."""
    if not (root / '.git').exists():
        return None
    tracked_paths = ls_files_fn(
        root,
        _tracked_pathspecs(root, packages, packages_root=packages_root),
        suffixes=None,
    )
    if tracked_paths is None:
        return None
    return {path.relative_to(root).as_posix() for path in tracked_paths}


# ============================================================================
# Private Helpers
# ============================================================================


def _manifest_scope_requested(env_name: str) -> bool:
    custom_requested = bool(str(os.environ.get(env_name, '') or '').strip()) if env_name else False
    return custom_requested or control_plane_manifest_requested(env=os.environ)


def _resolve_changed_package_dirs(
    root: Path,
    changed: Sequence[str],
    *,
    packages_root: str,
) -> Set[Path]:
    package_dirs: Set[Path] = set()
    packages_prefix = Path(packages_root).as_posix().rstrip('/') + '/'
    for item in changed:
        normalized = str(item or '').strip().replace('\\', '/')
        if not normalized.startswith(packages_prefix):
            continue
        parts = Path(normalized).parts
        if len(parts) < _MIN_PACKAGE_PARTS:
            continue
        package_dir = root / parts[0] / parts[1]
        if package_dir.is_dir():
            package_dirs.add(package_dir)
    return package_dirs


def _tracked_pathspecs(
    root: Path,
    packages: Sequence[PackageRecord],
    *,
    packages_root: str,
) -> List[str]:
    pathspecs: List[str] = []
    seen = set()
    for package in packages:
        try:
            parts = package.directory.relative_to(root).parts
        except ValueError:
            continue
        if len(parts) < _MIN_PACKAGE_PARTS:
            continue
        token = Path(*parts[:2]).as_posix()
        if token in seen:
            continue
        seen.add(token)
        pathspecs.append(token)
    return pathspecs or [packages_root]

"""Package path helpers for repo tooling.

Responsibility: Resolve package directories and module paths within the repo.
Usage: Call package_path()/package_src_paths() to locate package roots.
Boundary: Does not inspect package metadata beyond filesystem structure.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'iter_package_dirs',
    'iter_package_pyprojects',
    'package_module_name',
    'package_module_path',
    'package_path',
    'package_src_path',
    'package_src_paths',
    'packages_root',
]

# ============================================================================
# Public API
# ============================================================================


def packages_root(root: Optional[Path] = None) -> Path:
    """Return the packages/ root.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Path: Packages root path.
    """
    base = root or repo_root()
    return base / PACKAGES_DIRNAME


def iter_package_dirs(root: Optional[Path] = None) -> Iterable[Path]:
    """Iterate over package directories.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Iterable[Path]: Package directory paths.
    """
    packages_dir = packages_root(root)
    if not packages_dir.exists():
        return []
    return [entry for entry in sorted(packages_dir.iterdir()) if entry.is_dir()]


def iter_package_pyprojects(root: Optional[Path] = None) -> Iterable[Path]:
    """Iterate over package pyproject.toml paths.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Iterable[Path]: pyproject.toml paths.
    """
    paths: List[Path] = []
    for entry in iter_package_dirs(root):
        pyproject = entry / 'pyproject.toml'
        if pyproject.is_file():
            paths.append(pyproject)
    return paths


def package_path(package: str, root: Optional[Path] = None) -> Path:
    """Return the path to a package directory.

    Args:
        package (str): Package name.
        root (Optional[Path]): Repository root override.

    Returns:
        Path: Package directory path.
    """
    return packages_root(root) / package


def package_module_name(package: str) -> str:
    """Return the importable module name for a package.

    Args:
        package (str): Package name.

    Returns:
        str: Importable module name.
    """
    return package.replace('-', '_')


def package_src_path(package: str, root: Optional[Path] = None) -> Path:
    """Return the src/ directory for a package.

    Args:
        package (str): Package name.
        root (Optional[Path]): Repository root override.

    Returns:
        Path: Package src path.
    """
    return package_path(package, root) / 'src'


def package_module_path(package: str, root: Optional[Path] = None) -> Path:
    """Return the module path for a package.

    Args:
        package (str): Package name.
        root (Optional[Path]): Repository root override.

    Returns:
        Path: Package module path.
    """
    return package_src_path(package, root) / package_module_name(package)


def package_src_paths(root: Optional[Path] = None) -> List[Path]:
    """Return all package src/ directories.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        List[Path]: Package src directories.
    """
    base = root or repo_root()
    paths: List[Path] = []
    for entry in iter_package_dirs(base):
        src = entry / 'src'
        if src.is_dir():
            paths.append(src)
    return paths

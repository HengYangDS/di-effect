"""Package path helpers for repo tooling.

Responsibility: Resolve tracked package directories and module paths within the repo.
Usage: Call package_path()/package_src_paths() to locate canonical package roots.
Boundary: Prefer package topology policy and fall back to filesystem structure when absent.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.repo.layout.workspace import PACKAGES_DIRNAME

# ============================================================================
# Types and Constants
# ============================================================================

_PACKAGE_METADATA_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/package_metadata.toml')
_PACKAGE_SECTION_HEADER = '[[package]]'
_PACKAGE_NAME_PATTERN = re.compile(r'^\s*name\s*=\s*"([^"]+)"')
_PACKAGE_DISPOSITION_PATTERN = re.compile(r'^\s*disposition\s*=\s*"([^"]+)"')

# ============================================================================
# Public API
# ============================================================================


def packages_root(root: Optional[Path] = None) -> Path:
    """Return the packages/ root."""
    base = root or _default_repo_root()
    return base / PACKAGES_DIRNAME


def iter_package_dirs(root: Optional[Path] = None) -> Iterable[Path]:
    """Iterate over package directories."""
    base = root or _default_repo_root()
    packages_dir = packages_root(base)
    if not packages_dir.exists():
        return []
    topology_order = _tracked_package_order(base)
    if topology_order is None:
        return [entry for entry in sorted(packages_dir.iterdir()) if entry.is_dir()]
    package_dirs: List[Path] = []
    for package_name in topology_order:
        candidate = packages_dir / package_name
        if candidate.is_dir():
            package_dirs.append(candidate)
    return package_dirs


def iter_package_pyprojects(root: Optional[Path] = None) -> Iterable[Path]:
    """Iterate over package pyproject.toml paths."""
    paths: List[Path] = []
    for entry in iter_package_dirs(root):
        pyproject = entry / 'pyproject.toml'
        if pyproject.is_file():
            paths.append(pyproject)
    return paths


def package_path(package: str, root: Optional[Path] = None) -> Path:
    """Return the path to a package directory."""
    return packages_root(root) / package


def package_module_name(package: str) -> str:
    """Return the importable module name for a package."""
    return package.replace('-', '_')


def package_src_path(package: str, root: Optional[Path] = None) -> Path:
    """Return the src/ directory for a package."""
    return package_path(package, root) / 'src'


def package_module_path(package: str, root: Optional[Path] = None) -> Path:
    """Return the module path for a package."""
    return package_src_path(package, root) / package_module_name(package)


def package_src_paths(root: Optional[Path] = None) -> List[Path]:
    """Return all package src/ directories."""
    base = root or _default_repo_root()
    paths: List[Path] = []
    for entry in iter_package_dirs(base):
        src = entry / 'src'
        if src.is_dir():
            paths.append(src)
    return paths


# ============================================================================
# Private Helpers
# ============================================================================


def _tracked_package_order(root: Path) -> Optional[List[str]]:
    policy_path = root / _PACKAGE_METADATA_POLICY_DEFAULT_PATH
    if not policy_path.is_file():
        return None
    try:
        lines = read_lines(policy_path, encoding='utf-8')
    except OSError as exc:
        message = f'Failed to read package metadata policy at {policy_path}: {exc}'
        raise ValueError(message) from exc
    keep_packages: List[str] = []
    current_name: Optional[str] = None
    current_disposition: Optional[str] = None
    for raw_line in lines:
        line = raw_line.strip()
        if line == _PACKAGE_SECTION_HEADER:
            _append_keep_package(keep_packages, current_name, current_disposition)
            current_name = None
            current_disposition = None
            continue
        name_match = _PACKAGE_NAME_PATTERN.match(line)
        if name_match is not None:
            current_name = name_match.group(1).strip()
            continue
        disposition_match = _PACKAGE_DISPOSITION_PATTERN.match(line)
        if disposition_match is not None:
            current_disposition = disposition_match.group(1).strip()
    _append_keep_package(keep_packages, current_name, current_disposition)
    return keep_packages


def _append_keep_package(
    packages: List[str],
    name: Optional[str],
    disposition: Optional[str],
) -> None:
    if not name or disposition != 'keep':
        return
    packages.append(name)


def _default_repo_root() -> Path:
    checkout_root = _resolve_repo_root(Path.cwd())
    if _is_repo_checkout_root(checkout_root):
        return checkout_root
    return _resolve_repo_root(Path(__file__))


def _resolve_repo_root(start: Path) -> Path:
    candidate = start.expanduser().resolve()
    if candidate.is_file():
        candidate = candidate.parent
    parents = (candidate, *candidate.parents)
    for parent in parents:
        if _is_repo_checkout_root(parent):
            return parent
    for parent in parents:
        if (parent / '.git').exists():
            return parent
    for parent in parents:
        if (parent / 'pyproject.toml').is_file() and (parent / PACKAGES_DIRNAME).is_dir():
            return parent
    return candidate


def _is_repo_checkout_root(path: Path) -> bool:
    return (
        path.is_dir()
        and (path / '.git').exists()
        and (path / 'pyproject.toml').is_file()
        and (path / PACKAGES_DIRNAME).is_dir()
        and (path / '.config' / 'tooling').is_dir()
    )

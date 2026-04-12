"""Repo root pyproject helpers (SSOT).

Responsibility: Centralize root pyproject loading and nested value selection.
Usage: Import load_repo_pyproject()/find_repo_pyproject_*() from repo-owned readers.
Boundary: Read-only pyproject access; no filesystem writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Sequence

from di_effect_tooling.packaging.pyproject_io import load_pyproject

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'find_repo_pyproject_mapping',
    'find_repo_pyproject_value',
    'load_repo_pyproject',
    'require_repo_pyproject_mapping',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_pyproject_path(root: Path) -> Path:
    """Return the root pyproject path."""
    return root / 'pyproject.toml'


def _load_repo_pyproject_if_present(root: Path) -> Optional[Dict[str, object]]:
    """Return parsed root pyproject data when present."""
    path = _repo_pyproject_path(root)
    if not path.exists():
        return None
    return load_pyproject(path)


def _select_nested_value(data: object, *, path: Sequence[str]) -> Optional[object]:
    """Return one nested value when every path segment resolves."""
    current = data
    for key in path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
        if current is None:
            return None
    return current


# ============================================================================
# Public API
# ============================================================================


def load_repo_pyproject(root: Path) -> Dict[str, object]:
    """Return parsed root pyproject data."""
    return load_pyproject(_repo_pyproject_path(root))


def find_repo_pyproject_value(root: Path, *, path: Sequence[str]) -> Optional[object]:
    """Return one nested root pyproject value when present."""
    data = _load_repo_pyproject_if_present(root)
    if data is None:
        return None
    return _select_nested_value(data, path=path)


def find_repo_pyproject_mapping(root: Path, *, path: Sequence[str]) -> Optional[Dict[str, object]]:
    """Return one nested root pyproject mapping when present."""
    value = find_repo_pyproject_value(root, path=path)
    if not isinstance(value, dict):
        return None
    return value


def require_repo_pyproject_mapping(
    root: Path,
    *,
    path: Sequence[str],
    message: str,
) -> Dict[str, object]:
    """Return one nested root pyproject mapping or raise."""
    mapping = _select_nested_value(load_repo_pyproject(root), path=path)
    if not isinstance(mapping, dict):
        raise TypeError(message)
    return mapping

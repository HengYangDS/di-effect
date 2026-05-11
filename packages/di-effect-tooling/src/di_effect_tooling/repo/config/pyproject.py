"""Repo root pyproject helpers.

Responsibility: centralize root pyproject loading, nested value selection, and shared normalization helpers.
Usage: import load_repo_pyproject() and related selectors from repo-owned readers.
Boundary: read-only pyproject access only; no filesystem writes.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def load_repo_pyproject(root: Path) -> Dict[str, object]:
    """Return parsed root pyproject data."""
    return mapping_or_empty(load_pyproject(_repo_pyproject_path(root)))


def find_repo_pyproject_value(root: Path, *, path: Sequence[str]) -> Optional[object]:
    """Return one nested root pyproject value when present."""
    data = _load_repo_pyproject_if_present(root)
    if data is None:
        return None
    return _select_nested_value(data, path=path)


def find_repo_pyproject_mapping(root: Path, *, path: Sequence[str]) -> Optional[Dict[str, object]]:
    """Return one nested root pyproject mapping when present."""
    value = find_repo_pyproject_value(root, path=path)
    if not isinstance(value, MappingABC):
        return None
    return mapping_or_empty(value)


def require_pyproject_mapping_value(value: object, *, message: str) -> Dict[str, object]:
    """Return one mapping payload or raise."""
    if not isinstance(value, MappingABC):
        raise TypeError(message)
    return mapping_or_empty(value)


def require_pyproject_str_tuple(
    value: object,
    *,
    message: str,
    strip: bool = False,
    drop_empty: bool = False,
) -> Tuple[str, ...]:
    """Return one validated string tuple."""
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise TypeError(message)
    return collect_pyproject_str_tuple(value, strip=strip, drop_empty=drop_empty)


def collect_pyproject_str_tuple(
    value: object,
    *,
    strip: bool = False,
    drop_empty: bool = False,
) -> Tuple[str, ...]:
    """Return normalized string items from one optional list payload."""
    if not isinstance(value, list):
        return ()

    values = []
    for item in value:
        if not isinstance(item, str):
            continue
        token = item.strip() if strip else item
        if drop_empty and not token:
            continue
        values.append(token)
    return tuple(values)


def require_repo_pyproject_mapping(
    root: Path,
    *,
    path: Sequence[str],
    message: str,
) -> Dict[str, object]:
    """Return one nested root pyproject mapping or raise."""
    mapping = _select_nested_value(load_repo_pyproject(root), path=path)
    if not isinstance(mapping, MappingABC):
        raise TypeError(message)
    return mapping_or_empty(mapping)


# ============================================================================
# Private Helpers
# ============================================================================


def _repo_pyproject_path(root: Path) -> Path:
    return root / 'pyproject.toml'


def _load_repo_pyproject_if_present(root: Path) -> Optional[Dict[str, object]]:
    path = _repo_pyproject_path(root)
    if not path.exists():
        return None
    return mapping_or_empty(load_pyproject(path))


def _select_nested_value(data: object, *, path: Sequence[str]) -> Optional[object]:
    current = data
    for key in path:
        if not isinstance(current, MappingABC):
            return None
        current = mapping_or_empty(current).get(key)
        if current is None:
            return None
    return current

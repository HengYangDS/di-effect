"""Dependency key normalization helpers.

Responsibility: Normalize and validate dependency key inputs.
Usage: Use to coerce inputs into DepKey or NameKey.
Boundary: No registry mutation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional
from typing import Sequence

from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.normalize.path import normalize_path as _normalize_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ensure_dep_key',
    'normalize_dep_key',
    'normalize_path',
    'name_key_from_path',
]

# ============================================================================
# Public API
# ============================================================================


def normalize_path(path: Sequence[str]) -> str:
    return _normalize_path(path, field='Path')


def ensure_dep_key(value: DepKey) -> DepKey:
    if isinstance(value, (TypeKey, NameKey)):
        return value
    raise TypeError('DepKey must be TypeKey or NameKey')


def normalize_dep_key(value: Any) -> DepKey:
    if isinstance(value, (TypeKey, NameKey)):
        return value
    if isinstance(value, type):
        return TypeKey(value)
    raise TypeError('DepKey must be TypeKey or NameKey')


def name_key_from_path(path: Sequence[str], display: Optional[str] = None) -> NameKey:
    canonical = normalize_path(path)
    return NameKey(canonical=canonical, display=display)

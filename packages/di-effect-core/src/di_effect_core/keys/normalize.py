"""Dependency key normalization helpers.

Responsibility: Normalize and validate dependency key inputs so inputs stay canonical.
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
    """Normalize path segments into a canonical dotted name.

    Args:
        path: Sequence of path segments.

    Returns:
        Canonical dotted identifier.

    Raises:
        TypeError: If any segment is not a string.
        ValueError: If the normalized value is empty.
    """
    return _normalize_path(path, field='Path')


def ensure_dep_key(value: DepKey) -> DepKey:
    """Ensure a value is already a DepKey.

    Args:
        value: Candidate dependency key.

    Returns:
        The provided DepKey.

    Raises:
        TypeError: If the value is not a DepKey.
    """
    if isinstance(value, (TypeKey, NameKey)):
        return value
    raise TypeError('DepKey must be TypeKey or NameKey')


def normalize_dep_key(value: Any) -> DepKey:
    """Coerce a value into a DepKey when possible.

    Args:
        value: Candidate dependency key or dependency type.

    Returns:
        DepKey instance.

    Raises:
        TypeError: If the value cannot be coerced into a DepKey.
    """
    if isinstance(value, (TypeKey, NameKey)):
        return value
    if isinstance(value, type):
        return TypeKey(value)
    raise TypeError('DepKey must be TypeKey or NameKey')


def name_key_from_path(path: Sequence[str], display: Optional[str] = None) -> NameKey:
    """Construct a NameKey from path segments.

    Args:
        path: Sequence of path segments.
        display: Optional display label override.

    Returns:
        NameKey with normalized canonical value.
    """
    canonical = normalize_path(path)
    return NameKey(canonical=canonical, display=display)

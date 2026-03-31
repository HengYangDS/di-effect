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
from di_effect_core.normalize.path import normalize_path as normalize_path_source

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
        path (Sequence[str]): Sequence of path segments.

    Returns:
        str: Canonical dotted identifier.
    """
    return normalize_path_source(path, field='Path')


def ensure_dep_key(value: DepKey) -> DepKey:
    """Ensure a value is already a DepKey.

    Args:
        value (DepKey): Candidate dependency key.

    Returns:
        DepKey: The provided dependency key.

    Raises:
        TypeError: If the value is not a DepKey.
    """
    if isinstance(value, (TypeKey, NameKey)):
        return value
    raise TypeError('DepKey must be TypeKey or NameKey')


def normalize_dep_key(value: Any) -> DepKey:
    """Coerce a value into a DepKey when possible.

    Args:
        value (Any): Candidate dependency key or dependency type.

    Returns:
        DepKey: Normalized dependency key instance.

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
        path (Sequence[str]): Sequence of path segments.
        display (Optional[str]): Optional display label override.

    Returns:
        NameKey: Name key with normalized canonical value.
    """
    canonical = normalize_path(path)
    return NameKey(canonical=canonical, display=display)

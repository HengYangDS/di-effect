"""Dependency key normalization helpers.

Responsibility: Normalize and validate dependency key inputs so inputs stay canonical.
Usage: Use to coerce inputs into DepKey or NameKey.
Boundary: No registry mutation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.normalize.path import normalize_path as normalize_path_source

# ============================================================================
# Public API
# ============================================================================


def normalize_path(path: Sequence[str]) -> str:
    """Normalize path segments into a canonical dotted name."""
    return normalize_path_source(path, field='Path')


def ensure_dep_key(value: DepKey) -> DepKey:
    """Ensure a value is already a DepKey."""
    if isinstance(value, (TypeKey, NameKey)):
        return value
    raise TypeError('DepKey must be TypeKey or NameKey')


def normalize_dep_key(value: object) -> DepKey:
    """Coerce a value into a DepKey when possible."""
    if isinstance(value, (TypeKey, NameKey)):
        return value
    if isinstance(value, type):
        return TypeKey(value)
    raise TypeError('DepKey must be TypeKey or NameKey')


def name_key_from_path(path: Sequence[str], display: Optional[str] = None) -> NameKey:
    """Construct a NameKey from path segments."""
    canonical = normalize_path(path)
    return NameKey(canonical=canonical, display=display)

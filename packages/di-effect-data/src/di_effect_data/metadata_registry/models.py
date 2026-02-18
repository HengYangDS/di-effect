"""Metadata registry models.

Responsibility: Define metadata registry data shapes.
Usage: Use registry models for parsed metadata definitions.
Boundary: No validation or IO logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Tuple

from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'RegistryKey',
    'RegistryProfile',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class RegistryKey:
    """Schema for a single policy metadata key."""

    key: str
    scope: str
    type: str
    purpose: str
    example: Any
    enum: Tuple[str, ...] = ()


@frozen
class RegistryProfile:
    """Validation profile with required keys."""

    name: str
    required: Tuple[str, ...] = ()

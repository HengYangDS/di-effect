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
    """Schema for a single policy metadata key.

    Attributes:
        key (str): Metadata key name.
        scope (str): Scope where the key may appear.
        type (str): Declared value type for the key.
        purpose (str): Human-readable description of the key.
        example (Any): Example value for documentation or validation hints.
        enum (Tuple[str, ...]): Allowed values when the key is enum-constrained.
    """

    key: str
    scope: str
    type: str
    purpose: str
    example: Any
    enum: Tuple[str, ...] = ()


@frozen
class RegistryProfile:
    """Validation profile with required keys.

    Attributes:
        name (str): Profile name.
        required (Tuple[str, ...]): Required metadata keys for the profile.
    """

    name: str
    required: Tuple[str, ...] = ()

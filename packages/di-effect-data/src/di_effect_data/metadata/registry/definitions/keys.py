"""Metadata registry key definitions.

Responsibility: define one registry-key record and the canonical metadata-key syntax rule.
Usage: import `RegistryKey` or `is_valid_metadata_key` when building or validating registries.
Boundary: key-definition semantics only; no registry loading or default-state behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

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


def is_valid_metadata_key(key: str) -> bool:
    """Return whether one metadata key uses lower-case dot notation."""
    if not key or not isinstance(key, str):
        return False
    if key != key.lower():
        return False
    if '.' not in key:
        return False
    if key.startswith('.') or key.endswith('.'):
        return False
    parts = key.split('.')
    return all(parts)

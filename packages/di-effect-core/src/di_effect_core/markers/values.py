"""Value marker types.

Responsibility: Define Value and ConfigKey markers so behavior stays consistent.
Usage: Use in type hints for named values and config keys.
Boundary: No parsing or resolution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Generic

from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Value',
    'ConfigKey',
]

# ============================================================================
# Public API
# ============================================================================


class Value(Generic[T]):
    """Explicit value dependency marker (NameKey from parameter name)."""


class ConfigKey(Generic[T]):
    """Explicit config dependency marker (NameKey with config prefix)."""

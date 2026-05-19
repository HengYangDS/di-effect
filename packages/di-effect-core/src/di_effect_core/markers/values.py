"""Value marker types.

Responsibility: Define Value and ConfigKey markers so behavior stays consistent.
Usage: Use in type hints for named values and config keys.
Boundary: No parsing or resolution logic.
"""

# ============================================================================
# Public API
# ============================================================================


class Value[T]:
    """Explicit value dependency marker (NameKey from parameter name)."""


class ConfigKey[T]:
    """Explicit config dependency marker (NameKey with config prefix)."""

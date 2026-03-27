"""Label helpers for observability payloads.

Responsibility: Define shared label normalization utilities so behavior stays consistent.
Usage: Use when composing metrics or log labels.
Boundary: No emission or transport.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_core.keys.identity import key_display

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'comp_label',
    'dep_label',
]

# ============================================================================
# Public API
# ============================================================================


def dep_label(dep_key: Any) -> str:
    """Return a stable label for dependency keys with safe fallback.

    Args:
        dep_key (Any): Dependency key or key-like object.

    Returns:
        str: Label string for observability payloads.
    """
    try:
        return key_display(dep_key)
    except TypeError:
        return str(dep_key)


def comp_label(computation: Any) -> str:
    """Return a stable label for computations.

    Args:
        computation (Any): Computation or callable to label.

    Returns:
        str: Label string derived from wrapped callable names or type.
    """
    fn = getattr(computation, '_fn', computation)
    name = getattr(fn, '__name__', None)
    if isinstance(name, str) and name:
        return name
    return type(fn).__name__

"""Label helpers for observability payloads.

Responsibility: Define shared label normalization utilities.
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
    """Return a stable label for dependency keys with safe fallback."""
    try:
        return key_display(dep_key)
    except TypeError:
        return str(dep_key)


def comp_label(computation: Any) -> str:
    """Return a stable label for computations (prefer wrapped _fn name)."""
    fn = getattr(computation, '_fn', computation)
    name = getattr(fn, '__name__', None)
    if isinstance(name, str) and name:
        return name
    return type(fn).__name__

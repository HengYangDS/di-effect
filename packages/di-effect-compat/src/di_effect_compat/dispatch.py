"""Singledispatch compatibility helpers.

Responsibility: Provide singledispatch support so dispatch stays version-safe.
Usage: Use when dispatching behavior by runtime type.
Boundary: No dispatch registry policy.
"""

# ============================================================================
# Dependency Guard
# ============================================================================

def _load_singledispatchmethod():
    """Load singledispatchmethod compat symbol once."""
    try:
        from functools import singledispatchmethod
    except ImportError:  # pragma: no cover - Python < 3.8
        try:
            from singledispatchmethod import singledispatchmethod
        except ImportError as exc:
            raise ImportError('singledispatchmethod is required on Python < 3.8') from exc
    return singledispatchmethod


singledispatchmethod = _load_singledispatchmethod()

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'singledispatchmethod',
]

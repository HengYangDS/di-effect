"""Dispatch compatibility helpers (Python 3.6-3.13)."""

# ============================================================================
# Compatibility
# ============================================================================

try:
    from functools import singledispatchmethod
except ImportError:
    from singledispatchmethod import singledispatchmethod

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'singledispatchmethod',
]

"""singledispatchmethod compatibility helpers to avoid version checks
at call sites (Python 3.6+).

Usage:
    from di_effect_compat.dispatch import singledispatchmethod

Example:
    >>> class C:
    ...     @singledispatchmethod
    ...     def f(self, arg):
    ...         return 'default'
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'singledispatchmethod',
]

# ============================================================================
# Public API
# ============================================================================

try:
    from functools import singledispatchmethod
except ImportError:  # pragma: no cover - Python < 3.8
    from singledispatchmethod import singledispatchmethod

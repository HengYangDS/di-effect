"""singledispatchmethod compatibility helpers (Python 3.6+).

Usage:
    from di_effect_compat.dispatch import singledispatchmethod

Example:
    >>> class C:
    ...     @singledispatchmethod
    ...     def f(self, arg): return 'default'
"""

# ============================================================================
# Imports
# ============================================================================

import functools

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'singledispatchmethod',
]

# ============================================================================
# Public API
# ============================================================================

_singledispatchmethod = getattr(functools, 'singledispatchmethod', None)
if _singledispatchmethod is None:
    from singledispatchmethod import singledispatchmethod as _singledispatchmethod

singledispatchmethod = _singledispatchmethod

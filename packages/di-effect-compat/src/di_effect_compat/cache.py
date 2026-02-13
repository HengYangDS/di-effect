"""cache and cached_property compatibility helpers (Python 3.6+).

Usage:
    from di_effect_compat.cache import cache
    from di_effect_compat.cache import cached_property

Example:
    >>> @cache
    ... def compute(x): return x + 1
"""

# ============================================================================
# Imports
# ============================================================================

import functools
from functools import lru_cache

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'cache',
    'cached_property',
]

# ============================================================================
# Public API
# ============================================================================

_cache = getattr(functools, 'cache', None)
if _cache is None:
    cache = lru_cache(maxsize=None)
else:
    cache = _cache

_cached_property = getattr(functools, 'cached_property', None)
if _cached_property is None:
    from backports.cached_property import cached_property
else:
    cached_property = _cached_property

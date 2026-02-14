"""cache and cached_property compatibility helpers to avoid version checks
at call sites (Python 3.6+).

Usage:
    from di_effect_compat.cache import cache
    from di_effect_compat.cache import cached_property

Example:
    >>> @cache
    ... def compute(x):
    ...     return x + 1
"""

# ============================================================================
# Imports
# ============================================================================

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

try:
    from functools import cache
except ImportError:
    cache = lru_cache(maxsize=None)  # type: ignore[assignment]

try:
    from functools import cached_property
except ImportError:
    from backports.cached_property import cached_property

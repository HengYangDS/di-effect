"""Cache compatibility helpers (Python 3.6-3.13)."""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache

# ============================================================================
# Compatibility
# ============================================================================

# Cache
try:
    from functools import cache
except ImportError:
    cache = lru_cache(maxsize=None)  # type: ignore[assignment]

# Cached Property
try:
    from functools import cached_property
except ImportError:
    from backports.cached_property import cached_property

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'cache',
    'cached_property',
]

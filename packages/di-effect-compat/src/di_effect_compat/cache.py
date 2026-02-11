"""Cache compatibility helpers (Python 3.6-3.13)."""

try:
    from functools import cache
except ImportError:
    from functools import lru_cache as _lru_cache

    def cache(user_function):  # type: ignore[override]
        """Fallback cache decorator for Python <3.9."""
        return _lru_cache(maxsize=None)(user_function)

try:
    from functools import cached_property
except ImportError:
    from backports.cached_property import cached_property

__all__ = [
    'cache',
    'cached_property',
]

"""Caching service for the injector providers example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional

from examples._runtime.output import example_module_output

# ============================================================================
# Public API
# ============================================================================


class Cache:
    """In-memory cache."""

    def __init__(self, max_size: int = 1000) -> None:
        self.max_size = max_size
        self.data: Dict[str, str] = {}
        example_module_output(__name__).info('cache_created', max_size=max_size)

    def get(self, key: str) -> Optional[str]:
        """Get value from cache."""
        return self.data.get(key)

    def set(self, key: str, value: str) -> None:
        """Set value in cache."""
        if len(self.data) < self.max_size:
            self.data[key] = value

"""Contextlib compatibility helpers (Python 3.6-3.13)."""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Generator
from typing import Optional
from typing import TypeVar

# ============================================================================
# Compatibility
# ============================================================================

try:
    from contextlib import asynccontextmanager
    from contextlib import nullcontext
except ImportError:
    from async_generator import asynccontextmanager

    _T = TypeVar('_T')

    @contextmanager
    def nullcontext(enter_result: Optional[_T] = None) -> Generator[Optional[_T], None, None]:
        """No-op context manager for Python 3.6 (available in 3.7+)."""
        yield enter_result

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'asynccontextmanager',
    'nullcontext',
]

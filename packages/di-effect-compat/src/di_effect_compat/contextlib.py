"""contextlib compatibility helpers (Python 3.6+).

Usage:
    from di_effect_compat.contextlib import asynccontextmanager
    from di_effect_compat.contextlib import nullcontext

Example:
    >>> with nullcontext(1) as value:
    ...     pass
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
from contextlib import contextmanager
from typing import Generator
from typing import Optional
from typing import TypeVar

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'asynccontextmanager',
    'nullcontext',
]

# ============================================================================
# Types
# ============================================================================

_T = TypeVar('_T')

# ============================================================================
# Public API
# ============================================================================

_asynccontextmanager = getattr(contextlib, 'asynccontextmanager', None)
if _asynccontextmanager is None:
    from async_generator import asynccontextmanager as _asynccontextmanager

asynccontextmanager = _asynccontextmanager

_nullcontext = getattr(contextlib, 'nullcontext', None)
if _nullcontext is None:

    @contextmanager
    def nullcontext(enter_result: Optional[_T] = None) -> Generator[Optional[_T], None, None]:
        """No-op context manager for Python 3.6 (available in 3.7+)."""
        yield enter_result
else:
    nullcontext = _nullcontext

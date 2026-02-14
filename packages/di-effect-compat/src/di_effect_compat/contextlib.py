"""contextlib compatibility helpers to avoid version checks (Python 3.6+).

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

from contextlib import contextmanager
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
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

if TYPE_CHECKING:
    asynccontextmanager: Callable[..., Any]

    def nullcontext(enter_result: Optional[_T] = None) -> Generator[Optional[_T], None, None]:
        """Provide a no-op context manager."""
        yield enter_result
else:
    try:
        from contextlib import asynccontextmanager
        from contextlib import nullcontext
    except (ImportError, AttributeError):  # pragma: no cover - Python < 3.7
        from async_generator import asynccontextmanager

        @contextmanager
        def nullcontext(enter_result: Optional[_T] = None) -> Generator[Optional[_T], None, None]:
            """Provide a no-op context manager.

            Args:
                enter_result: Value returned from the context manager.
            Returns:
                A context manager that yields enter_result.
            Example:
                >>> with nullcontext(1) as value:
                ...     pass
            """
            yield enter_result

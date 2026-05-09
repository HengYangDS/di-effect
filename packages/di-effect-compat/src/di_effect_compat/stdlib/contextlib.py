"""Context manager compatibility helpers.

Responsibility: Provide contextlib utilities so call sites avoid version checks.
Usage: Use for async context manager helpers when needed.
Boundary: No IO or lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import AsyncContextManager
from typing import AsyncIterator
from typing import Callable
from typing import Generator
from typing import Optional
from typing import TypeVar
from typing import cast

# ============================================================================
# Types and Constants
# ============================================================================

_AsyncT = TypeVar('_AsyncT')
try:
    from contextlib import asynccontextmanager as _stdlib_asynccontextmanager

    _asynccontextmanager_impl = cast(
        Callable[
            [Callable[..., AsyncIterator[object]]],
            Callable[..., AsyncContextManager[object]],
        ],
        _stdlib_asynccontextmanager,
    )
except (ImportError, AttributeError):  # pragma: no cover - Python < 3.7
    try:
        _async_generator = __import__('async_generator')
    except ImportError as exc:
        raise ImportError('async-generator is required on Python < 3.7') from exc
    _asynccontextmanager_impl = cast(
        Callable[
            [Callable[..., AsyncIterator[object]]],
            Callable[..., AsyncContextManager[object]],
        ],
        _async_generator.asynccontextmanager,
    )

# ============================================================================
# Public API
# ============================================================================


def asynccontextmanager(
    func: Callable[..., AsyncIterator[_AsyncT]],
) -> Callable[..., AsyncContextManager[_AsyncT]]:
    """Return an async context-manager decorator compatible across Python versions."""
    return cast(Callable[..., AsyncContextManager[_AsyncT]], _asynccontextmanager_impl(func))


@contextmanager
def nullcontext(
    enter_result: Optional[object] = None,
) -> Generator[Optional[object], None, None]:
    """Provide a no-op context manager."""
    yield enter_result

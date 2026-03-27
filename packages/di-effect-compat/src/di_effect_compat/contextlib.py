"""Context manager compatibility helpers.

Responsibility: Provide contextlib utilities so call sites avoid version checks.
Usage: Use for async context manager helpers when needed.
Boundary: No IO or lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Generator
from typing import Optional

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    from contextlib import asynccontextmanager
    from contextlib import nullcontext
except (ImportError, AttributeError):  # pragma: no cover - Python < 3.7
    try:
        from async_generator import asynccontextmanager  # type: ignore[no-redef]
    except ImportError as exc:
        raise ImportError('async-generator is required on Python < 3.7') from exc

    @contextmanager  # type: ignore[no-redef]
    def nullcontext(
        enter_result: Optional[object] = None,
    ) -> Generator[Optional[object], None, None]:
        """Provide a no-op context manager.

        Args:
            enter_result (Optional[object]): Optional value yielded on enter.

        Yields:
            Optional[object]: Value yielded on enter.

        Examples:
            >>> with nullcontext(42) as value:
            ...     assert value == 42
        """
        yield enter_result

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'asynccontextmanager',
    'nullcontext',
]

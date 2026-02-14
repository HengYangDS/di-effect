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
from typing import Generator
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'asynccontextmanager',
    'nullcontext',
]

# ============================================================================
# Public API
# ============================================================================

try:
    from contextlib import asynccontextmanager
    from contextlib import nullcontext
except (ImportError, AttributeError):  # pragma: no cover - Python < 3.7
    from async_generator import asynccontextmanager  # type: ignore[no-redef]

    @contextmanager  # type: ignore[no-redef]
    def nullcontext(
        enter_result: Optional[object] = None,
    ) -> Generator[Optional[object], None, None]:
        """Provide a no-op context manager."""
        yield enter_result

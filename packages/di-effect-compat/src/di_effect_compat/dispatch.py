"""Singledispatch compatibility helpers.

Responsibility: Provide singledispatch support so dispatch stays version-safe.
Usage: Use when dispatching behavior by runtime type.
Boundary: No dispatch registry policy.
"""

# ============================================================================
# Dependency Guard
# ============================================================================

from importlib import import_module
from typing import Any
from typing import Callable
from typing import cast


def _load_singledispatchmethod() -> Callable[..., Any]:
    """Load singledispatchmethod compat symbol once.

    Returns:
        Callable[..., Any]: The available ``singledispatchmethod`` implementation.

    Raises:
        ImportError: If no compatible implementation is installed.
    """
    try:
        from functools import singledispatchmethod as stdlib_singledispatchmethod

        return cast(Callable[..., Any], stdlib_singledispatchmethod)
    except ImportError:  # pragma: no cover - Python < 3.8
        try:
            compat_module = import_module('singledispatchmethod')
        except ImportError as exc:
            raise ImportError('singledispatchmethod is required on Python < 3.8') from exc
        return cast(Callable[..., Any], cast(Any, compat_module).singledispatchmethod)


singledispatchmethod = _load_singledispatchmethod()

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'singledispatchmethod',
]

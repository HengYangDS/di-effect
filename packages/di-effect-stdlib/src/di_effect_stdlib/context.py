"""Context utilities for request-scoped metadata.

Responsibility: Provide helpers for context handling so call sites stay consistent.
Usage: Use when attaching or reading request context.
Boundary: No transport or framework integration.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any
from typing import Dict
from typing import Generic
from typing import Iterator
from typing import Optional
from typing import cast

from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ScopedContextVar',
    'get_context_value',
    'scoped_context',
    'set_context_value',
]

# ============================================================================
# Types and Constants
# ============================================================================

_ContextValues = Dict[str, Any]

# ============================================================================
# Public API
# ============================================================================


def get_context_value(key: str, default: Any = None) -> Any:
    """Retrieve a value from the current scoped context.

    Args:
        key (str): Context key to look up.
        default (Any): Default value when the key is missing.

    Returns:
        Any: Stored value or the provided default.
    """
    ctx = cast(Optional[_ContextValues], _GLOBAL_CONTEXT.get())
    return ctx.get(key, default) if ctx is not None else default


def set_context_value(key: str, value: Any) -> None:
    """Set a value in the current scoped context.

    Args:
        key (str): Context key to set.
        value (Any): Value to store under the key.
    """
    ctx = cast(Optional[_ContextValues], _GLOBAL_CONTEXT.get())
    ctx_copy: _ContextValues = ctx.copy() if ctx is not None else {}
    ctx_copy[key] = value
    _GLOBAL_CONTEXT.set(ctx_copy)


@contextmanager
def scoped_context(**kwargs: Any) -> Iterator[None]:
    """Temporarily layer scoped context values.

    Args:
        **kwargs (Any): Context values to apply for the duration.

    Yields:
        None: None.

    Examples:
        >>> with scoped_context(precision=4):
        ...     _ = get_context_value('precision')  # 4
        >>> _ = get_context_value('precision')  # None
    """
    ctx = cast(Optional[_ContextValues], _GLOBAL_CONTEXT.get())
    new_ctx: _ContextValues = {**(ctx if ctx is not None else {}), **kwargs}
    token = _GLOBAL_CONTEXT.set(new_ctx)
    try:
        yield
    finally:
        _GLOBAL_CONTEXT.reset(token)


class ScopedContextVar(Generic[T]):
    """Thread-safe, context-aware variable wrapper.

    Notes:
        Provides typed access to ContextVar values with scoped setters.
    """

    __slots__ = ('_var',)

    def __init__(self, name: str, *, default: Optional[T] = None):
        """Initialize the scoped context variable.

        Args:
            name (str): Context variable name.
            default (Optional[T]): Default value when unset.
        """
        self._var = cast(Any, ContextVar(name, default=default))

    def get(self) -> Optional[T]:
        """Return the current value.

        Returns:
            Optional[T]: Computed result.
        """
        return cast(Optional[T], self._var.get())

    @contextmanager
    def set(self, value: T) -> Iterator[None]:
        """Temporarily set the value within a context.

        Args:
            value (T): Value to set for the duration.

        Yields:
            None: None.
        """
        token = self._var.set(value)
        try:
            yield
        finally:
            self._var.reset(token)


# ============================================================================
# Module State
# ============================================================================

# Single contextvar holding a dictionary of scoped settings.
# Use None as default to avoid mutable default issues (B039).
_GLOBAL_CONTEXT = cast(
    Any,
    ContextVar(
        'global_context',
        default=None,
    ),
)

"""Global execution context and thread-local state management.

Uses contextvars to maintain scoped configuration across concurrent tasks.

Example:
    >>> with scoped_context(precision=4, user_id=123):
    ...     print(get_context_value('precision'))  # 4
    >>> print(get_context_value('precision'))  # None

    >>> var = ScopedContextVar[int]('counter', default=0)
    >>> with var.set(42):
    ...     print(var.get())  # 42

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
from typing import TypeVar

T = TypeVar('T')

# ============================================================================
# Public API
# ============================================================================

__all__ = [
    'ScopedContextVar',
    'get_context_value',
    'scoped_context',
    'set_context_value',
]

# ============================================================================
# Global Registry
# ============================================================================

# Single contextvar holding a dictionary of scoped settings
# Use None as default to avoid mutable default issues (B039)
_GLOBAL_CONTEXT: ContextVar[Dict[str, Any]] = ContextVar('global_context', default=None)

# ============================================================================
# Accessors
# ============================================================================

def get_context_value(key: str, default: Any = None) -> Any:
    """Retrieve a value from the current scoped context."""
    ctx = _GLOBAL_CONTEXT.get()
    return ctx.get(key, default) if ctx is not None else default

def set_context_value(key: str, value: Any) -> None:
    """Set a value in the current scoped context (mutates current dict)."""
    ctx = _GLOBAL_CONTEXT.get()
    ctx_copy = ctx.copy() if ctx is not None else {}
    ctx_copy[key] = value
    _GLOBAL_CONTEXT.set(ctx_copy)

@contextmanager
def scoped_context(**kwargs: Any) -> Iterator[None]:
    """Context manager to create a temporary nested execution context.

    Examples:
        >>> with scoped_context(precision=4):
        ...     print(get_context_value('precision')) # 4
        >>> print(get_context_value('precision')) # None
    """
    ctx = _GLOBAL_CONTEXT.get()
    new_ctx = {**(ctx if ctx is not None else {}), **kwargs}
    token = _GLOBAL_CONTEXT.set(new_ctx)
    try:
        yield
    finally:
        _GLOBAL_CONTEXT.reset(token)

# ============================================================================
# Scoped Context Variable
# ============================================================================

class ScopedContextVar(Generic[T]):
    """Thread-safe, context-aware variable wrapper.

    Provides a convenient interface around ContextVar with typed access.
    """

    __slots__ = ('_var',)

    def __init__(self, name: str, *, default: Optional[T] = None):
        self._var: ContextVar[Optional[T]] = ContextVar(name, default=default)

    def get(self) -> Optional[T]:
        """Get the current value."""
        return self._var.get()

    @contextmanager
    def set(self, value: T) -> Iterator[None]:
        """Context manager to temporarily set a value."""
        token = self._var.set(value)
        try:
            yield
        finally:
            self._var.reset(token)





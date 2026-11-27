"""Context utilities for request-scoped metadata.

Responsibility: Provide helpers for context handling so call sites stay consistent.
Usage: Use when attaching or reading request context.
Boundary: No transport or framework integration.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING
from typing import cast

if TYPE_CHECKING:
    from collections.abc import Generator

# ============================================================================
# Public API
# ============================================================================


def get_context_value(key: str, default: object = None) -> object:
    """Retrieve a value from the current scoped context."""
    ctx = _GLOBAL_CONTEXT.get()
    return ctx.get(key, default) if ctx is not None else default


def set_context_value(key: str, value: object) -> None:
    """Set a value in the current scoped context."""
    ctx = _GLOBAL_CONTEXT.get()
    ctx_copy = ctx.copy() if ctx is not None else {}
    ctx_copy[key] = value
    _GLOBAL_CONTEXT.set(ctx_copy)


@contextmanager
def scoped_context(**kwargs: object) -> Generator[None, None, None]:
    """Temporarily layer scoped context values."""
    ctx = _GLOBAL_CONTEXT.get()
    new_ctx = {**(ctx if ctx is not None else {}), **kwargs}
    token = _GLOBAL_CONTEXT.set(new_ctx)
    try:
        yield
    finally:
        _GLOBAL_CONTEXT.reset(token)


class ScopedContextVar[T]:
    """Thread-safe, context-aware variable wrapper."""

    __slots__ = ("_var",)

    def __init__(self, name: str, *, default: T | None = None) -> None:
        """Initialize the scoped context variable."""
        self._var: ContextVar[T | None] = ContextVar(name, default=default)

    def get(self) -> T | None:
        """Return the current value."""
        return self._var.get()

    @contextmanager
    def set(self, value: T) -> Generator[None, None, None]:
        """Temporarily set the value within a context."""
        token = self._var.set(value)
        try:
            yield
        finally:
            self._var.reset(token)


# ============================================================================
# Module State
# ============================================================================

_ContextDict = dict[str, object]
# Single contextvar holding a dictionary of scoped settings.
# Use None as default to avoid mutable default issues (B039).
_GLOBAL_CONTEXT = cast(
    "ContextVar[_ContextDict | None]",
    ContextVar(
        "global_context",
        default=None,
    ),
)

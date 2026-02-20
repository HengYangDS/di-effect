"""Stream scope bindings for message consumers.

Responsibility: Bind StreamContext to a scope for consumer handling.
Usage: Use to wrap handlers and manage message-scoped context.
Boundary: No message parsing or header extraction.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional

from di_effect_core.scope.builder import context_builder
from di_effect_stream.scopes.core import DEFAULT_STREAM_KEY
from di_effect_stream.scopes.core import StreamContext

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'stream_scope',
    'get_stream_context',
    'wrap_consumer',
    'wrap_async_consumer',
]

# ============================================================================
# Public API
# ============================================================================


@contextmanager
def stream_scope(
    context: Optional[StreamContext] = None,
    *,
    key: str = DEFAULT_STREAM_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Iterator[Optional[StreamContext]]:
    """Enter a message scope and bind the StreamContext if provided."""
    builder = context_builder(key, bindings)
    with builder.scope(context):
        yield context


def get_stream_context(key: str = DEFAULT_STREAM_KEY) -> Optional[StreamContext]:
    """Return the current StreamContext from the request scope."""
    return context_builder(key).get()


def wrap_consumer(
    handler: Callable[..., Any],
    *,
    context_factory: Optional[Callable[[Any], Optional[StreamContext]]] = None,
    key: str = DEFAULT_STREAM_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Callable[..., Any]:
    """Wrap a consumer handler, ensuring message scope bindings for each call."""
    builder = context_builder(key, bindings)
    factory = None
    if context_factory is not None:
        ctx_factory = context_factory

        def factory(message: Any, *_args: Any, **_kwargs: Any) -> Optional[StreamContext]:
            return ctx_factory(message)

    return builder.wrap(handler, context_factory=factory)


def wrap_async_consumer(
    handler: Callable[..., Any],
    *,
    context_factory: Optional[Callable[[Any], Optional[StreamContext]]] = None,
    key: str = DEFAULT_STREAM_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Callable[..., Any]:
    """Wrap an async consumer handler, ensuring message scope bindings for each call."""
    builder = context_builder(key, bindings)
    factory = None
    if context_factory is not None:
        ctx_factory = context_factory

        def factory(message: Any, *_args: Any, **_kwargs: Any) -> Optional[StreamContext]:
            return ctx_factory(message)

    return builder.wrap_async(handler, context_factory=factory)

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
from di_effect_orchestration.streaming.scopes.core import DEFAULT_STREAM_KEY
from di_effect_orchestration.streaming.scopes.core import StreamContext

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
    """Enter a message scope and bind the StreamContext if provided.

    Args:
        context (Optional[StreamContext]): Optional stream context to bind.
        key (str): Scope binding key for the stream context.
        bindings (Optional[Mapping[str, object]]): Optional additional scope bindings.

    Yields:
        Optional[StreamContext]: Active stream context bound to the scope.
    """
    builder = context_builder(key, bindings)
    with builder.scope(context):
        yield context


def get_stream_context(key: str = DEFAULT_STREAM_KEY) -> Optional[StreamContext]:
    """Return the current StreamContext from the request scope.

    Args:
        key (str): Scope binding key for the stream context.

    Returns:
        Optional[StreamContext]: Current stream context bound to the scope.
    """
    return context_builder(key).get()


def wrap_consumer(
    handler: Callable[..., Any],
    *,
    context_factory: Optional[Callable[[Any], Optional[StreamContext]]] = None,
    key: str = DEFAULT_STREAM_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Callable[..., Any]:
    """Wrap a consumer handler, ensuring message scope bindings for each call.

    Args:
        handler (Callable[..., Any]): Consumer handler to wrap.
        context_factory (Optional[Callable[[Any], Optional[StreamContext]]]): Optional factory
            deriving stream context from the message.
        key (str): Scope binding key for the stream context.
        bindings (Optional[Mapping[str, object]]): Optional additional scope bindings.

    Returns:
        Callable[..., Any]: Wrapped consumer handler.
    """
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
    """Wrap an async consumer handler, ensuring message scope bindings for each call.

    Args:
        handler (Callable[..., Any]): Async consumer handler to wrap.
        context_factory (Optional[Callable[[Any], Optional[StreamContext]]]): Optional factory
            deriving stream context from the message.
        key (str): Scope binding key for the stream context.
        bindings (Optional[Mapping[str, object]]): Optional additional scope bindings.

    Returns:
        Callable[..., Any]: Wrapped async consumer handler.
    """
    builder = context_builder(key, bindings)
    factory = None
    if context_factory is not None:
        ctx_factory = context_factory

        def factory(message: Any, *_args: Any, **_kwargs: Any) -> Optional[StreamContext]:
            return ctx_factory(message)

    return builder.wrap_async(handler, context_factory=factory)

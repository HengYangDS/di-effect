"""Stream scope bindings for message consumers.

Responsibility: Bind StreamContext to a scope for consumer handling.
Usage: Use to wrap handlers and manage message-scoped context.
Boundary: No message parsing or header extraction.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Generator
from collections.abc import Mapping
from contextlib import contextmanager

from di_effect_core.scope.builder import context_builder
from di_effect_orchestration.stream.core import DEFAULT_STREAM_KEY
from di_effect_orchestration.stream.core import StreamContext

# ============================================================================
# Public API
# ============================================================================


@contextmanager
def stream_scope(
    context: StreamContext | None = None,
    *,
    key: str = DEFAULT_STREAM_KEY,
    bindings: Mapping[str, object] | None = None,
) -> Generator[StreamContext | None, None, None]:
    """Enter a message scope and bind the StreamContext if provided."""
    builder = context_builder(key, bindings)
    with builder.scope(context):
        yield context


def get_stream_context(key: str = DEFAULT_STREAM_KEY) -> StreamContext | None:
    """Return the current StreamContext from the request scope."""
    return context_builder(key).get()


def wrap_consumer[**P, R](
    handler: Callable[P, R],
    *,
    context_factory: Callable[[object], StreamContext | None] | None = None,
    key: str = DEFAULT_STREAM_KEY,
    bindings: Mapping[str, object] | None = None,
) -> Callable[P, R]:
    """Wrap a consumer handler, ensuring message scope bindings for each call."""
    builder = context_builder(key, bindings)
    factory = None
    if context_factory is not None:
        ctx_factory = context_factory

        def factory(message: object, *_args: object, **_kwargs: object) -> StreamContext | None:
            return ctx_factory(message)

    return builder.wrap(handler, context_factory=factory)


def wrap_async_consumer[**P, R](
    handler: Callable[P, Awaitable[R]],
    *,
    context_factory: Callable[[object], StreamContext | None] | None = None,
    key: str = DEFAULT_STREAM_KEY,
    bindings: Mapping[str, object] | None = None,
) -> Callable[P, Awaitable[R]]:
    """Wrap an async consumer handler, ensuring message scope bindings for each call."""
    builder = context_builder(key, bindings)
    factory = None
    if context_factory is not None:
        ctx_factory = context_factory

        def factory(message: object, *_args: object, **_kwargs: object) -> StreamContext | None:
            return ctx_factory(message)

    return builder.wrap_async(handler, context_factory=factory)

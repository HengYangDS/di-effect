"""Web transport helpers for the shared invocation surface.

Responsibility: Adapt headers, ASGI, WSGI, and framework requests onto InvocationContext.
Usage: Use when binding request context for HTTP-facing entrypoints.
Boundary: Transport helpers only; the canonical invocation contract lives in invocation.py.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Awaitable
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional

from di_effect_surface.context.invocation import DEFAULT_INVOCATION_KEY
from di_effect_surface.context.invocation import InvocationContext
from di_effect_surface.context.invocation import get_invocation_context
from di_effect_surface.context.invocation import invocation_context_scope

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_REQUEST_KEY = 'web.request'
RequestContext = InvocationContext

# ============================================================================
# Public API
# ============================================================================


@contextmanager
def request_scope(
    context: Optional[RequestContext] = None,
    *,
    key: str = DEFAULT_REQUEST_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Iterator[Optional[RequestContext]]:
    """Enter a request scope and bind the RequestContext if provided."""
    with invocation_context_scope(
        context,
        key=DEFAULT_INVOCATION_KEY,
        alias_keys=(key,),
        bindings=bindings,
    ):
        yield context


def get_request_context(key: str = DEFAULT_REQUEST_KEY) -> Optional[RequestContext]:
    """Return the current RequestContext from the request scope."""
    return get_invocation_context(key)


def wrap_wsgi_app(
    app: Callable[..., object],
    *,
    context_factory: Optional[Callable[[Mapping[str, object]], Optional[RequestContext]]] = None,
    key: str = DEFAULT_REQUEST_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Callable[..., object]:
    """Wrap a WSGI app, ensuring request scope bindings for each call."""

    def _wrapped(environ: Mapping[str, object], *args: object, **kwargs: object) -> object:
        context = context_factory(environ) if context_factory is not None else None
        with request_scope(context, key=key, bindings=bindings):
            return app(environ, *args, **kwargs)

    return _wrapped


def wrap_asgi_app(
    app: Callable[..., Awaitable[object]],
    *,
    context_factory: Optional[Callable[[Mapping[str, object]], Optional[RequestContext]]] = None,
    key: str = DEFAULT_REQUEST_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Callable[..., object]:
    """Wrap an ASGI app, ensuring request scope bindings for each call."""

    async def _wrapped(scope: Mapping[str, object], *args: object, **kwargs: object) -> object:
        context = context_factory(scope) if context_factory is not None else None
        with request_scope(context, key=key, bindings=bindings):
            return await app(scope, *args, **kwargs)

    return _wrapped

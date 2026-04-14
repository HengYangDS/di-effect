"""Request scope helpers for ASGI/WSGI integrations.

Responsibility: Adapt web transports onto the shared invocation surface.
Usage: Use to bridge ASGI/WSGI systems into di-effect.
Boundary: Transport helpers only; the invocation contract itself lives in di-effect-core.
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
from typing import cast

from di_effect_stdlib.headers import header_mapping_from
from di_effect_stdlib.headers import normalize_header_name
from di_effect_core.runtime.invocation import DEFAULT_INVOCATION_KEY
from di_effect_core.runtime.invocation import DEFAULT_REQUEST_ID_KEY
from di_effect_core.runtime.invocation import DEFAULT_TRACE_ID_KEY
from di_effect_core.runtime.invocation import DEFAULT_USER_ID_KEY
from di_effect_core.runtime.invocation import InvocationContext
from di_effect_core.runtime.invocation import get_invocation_context
from di_effect_core.runtime.invocation import invocation_context_from_mapping
from di_effect_core.runtime.invocation import invocation_context_scope

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_REQUEST_KEY',
    'DEFAULT_REQUEST_ID_HEADER',
    'DEFAULT_USER_ID_HEADER',
    'DEFAULT_TRACE_ID_HEADER',
    'RequestContext',
    'request_context_from_headers',
    'request_context_from_asgi_scope',
    'request_context_from_wsgi_environ',
    'request_scope',
    'get_request_context',
    'wrap_wsgi_app',
    'wrap_asgi_app',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_REQUEST_KEY = 'web.request'
DEFAULT_REQUEST_ID_HEADER = DEFAULT_REQUEST_ID_KEY
DEFAULT_USER_ID_HEADER = DEFAULT_USER_ID_KEY
DEFAULT_TRACE_ID_HEADER = DEFAULT_TRACE_ID_KEY
RequestContext = InvocationContext

# ============================================================================
# Public API
# ============================================================================


def request_context_from_headers(
    headers: Optional[Mapping[object, Any]],
    *,
    request_id_header: str = DEFAULT_REQUEST_ID_HEADER,
    user_id_header: str = DEFAULT_USER_ID_HEADER,
    trace_id_header: str = DEFAULT_TRACE_ID_HEADER,
    metadata: Optional[Mapping[str, object]] = None,
) -> 'RequestContext':
    """Build a RequestContext from a header mapping.

    Args:
        headers (Optional[Mapping[object, Any]]): Input headers.
        request_id_header (str): Input request id header.
        user_id_header (str): Input user id header.
        trace_id_header (str): Input trace id header.
        metadata (Optional[Mapping[str, object]]): Metadata mapping.

    Returns:
        RequestContext: Computed result.
    """
    return cast(
        RequestContext,
        invocation_context_from_mapping(
            headers,
            request_id_key=request_id_header,
            user_id_key=user_id_header,
            trace_id_key=trace_id_header,
            metadata=metadata,
        ),
    )


def request_context_from_asgi_scope(
    scope: Mapping[str, Any],
    *,
    request_id_header: str = DEFAULT_REQUEST_ID_HEADER,
    user_id_header: str = DEFAULT_USER_ID_HEADER,
    trace_id_header: str = DEFAULT_TRACE_ID_HEADER,
    metadata: Optional[Mapping[str, object]] = None,
) -> 'RequestContext':
    """Build a RequestContext from an ASGI scope.

    Args:
        scope (Mapping[str, Any]): Input scope.
        request_id_header (str): Input request id header.
        user_id_header (str): Input user id header.
        trace_id_header (str): Input trace id header.
        metadata (Optional[Mapping[str, object]]): Metadata mapping.

    Returns:
        RequestContext: Computed result.
    """
    raw_headers = scope.get('headers') if scope else None
    headers = header_mapping_from(raw_headers)
    return request_context_from_headers(
        headers,
        request_id_header=request_id_header,
        user_id_header=user_id_header,
        trace_id_header=trace_id_header,
        metadata=metadata,
    )


def request_context_from_wsgi_environ(
    environ: Mapping[str, Any],
    *,
    request_id_header: str = DEFAULT_REQUEST_ID_HEADER,
    user_id_header: str = DEFAULT_USER_ID_HEADER,
    trace_id_header: str = DEFAULT_TRACE_ID_HEADER,
    metadata: Optional[Mapping[str, object]] = None,
) -> 'RequestContext':
    """Build a RequestContext from a WSGI environ mapping.

    Args:
        environ (Mapping[str, Any]): Input environ.
        request_id_header (str): Input request id header.
        user_id_header (str): Input user id header.
        trace_id_header (str): Input trace id header.
        metadata (Optional[Mapping[str, object]]): Metadata mapping.

    Returns:
        RequestContext: Computed result.
    """

    def _get_wsgi_header(name: str) -> Optional[Any]:
        key = 'HTTP_' + normalize_header_name(name).replace('-', '_').upper()
        return environ.get(key)

    headers = cast(
        Mapping[object, Any],
        {
            request_id_header: _get_wsgi_header(request_id_header),
            user_id_header: _get_wsgi_header(user_id_header),
            trace_id_header: _get_wsgi_header(trace_id_header),
        },
    )
    return request_context_from_headers(
        headers,
        request_id_header=request_id_header,
        user_id_header=user_id_header,
        trace_id_header=trace_id_header,
        metadata=metadata,
    )


@contextmanager
def request_scope(
    context: Optional[RequestContext] = None,
    *,
    key: str = DEFAULT_REQUEST_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Iterator[Optional[RequestContext]]:
    """Enter a request scope and bind the RequestContext if provided.

    Args:
        context (Optional[RequestContext]): Input context.
        key (str): Lookup key.
        bindings (Optional[Mapping[str, object]]): Input bindings.

    Yields:
        Optional[RequestContext]: Computed result.
    """
    with invocation_context_scope(
        context,
        key=DEFAULT_INVOCATION_KEY,
        alias_keys=(key,),
        bindings=bindings,
    ):
        yield context


def get_request_context(key: str = DEFAULT_REQUEST_KEY) -> Optional['RequestContext']:
    """Return the current RequestContext from the request scope.

    Args:
        key (str): Lookup key.

    Returns:
        Optional['RequestContext']: Computed result.
    """
    return cast(Optional[RequestContext], get_invocation_context(key))


def wrap_wsgi_app(
    app: Callable[..., Any],
    *,
    context_factory: Optional[Callable[[Mapping[str, Any]], Optional['RequestContext']]] = None,
    key: str = DEFAULT_REQUEST_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Callable[..., Any]:
    """Wrap a WSGI app, ensuring request scope bindings for each call.

    Args:
        app (Callable[..., Any]): Input app.
        context_factory (Optional[Callable[[Mapping[str, Any]], Optional['RequestContext']]]): Input context factory.
        key (str): Lookup key.
        bindings (Optional[Mapping[str, object]]): Input bindings.

    Returns:
        Callable[..., Any]: Computed result.
    """

    def _wrapped(environ: Mapping[str, Any], *args: Any, **kwargs: Any) -> Any:
        context = context_factory(environ) if context_factory is not None else None
        with request_scope(context, key=key, bindings=bindings):
            return app(environ, *args, **kwargs)

    return _wrapped


def wrap_asgi_app(
    app: Callable[..., Any],
    *,
    context_factory: Optional[Callable[[Mapping[str, Any]], Optional['RequestContext']]] = None,
    key: str = DEFAULT_REQUEST_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Callable[..., Any]:
    """Wrap an ASGI app, ensuring request scope bindings for each call.

    Args:
        app (Callable[..., Any]): Input app.
        context_factory (Optional[Callable[[Mapping[str, Any]], Optional['RequestContext']]]): Input context factory.
        key (str): Lookup key.
        bindings (Optional[Mapping[str, object]]): Input bindings.

    Returns:
        Callable[..., Any]: Computed result.
    """

    async def _wrapped(scope: Mapping[str, Any], *args: Any, **kwargs: Any) -> Any:
        context = context_factory(scope) if context_factory is not None else None
        with request_scope(context, key=key, bindings=bindings):
            return await app(scope, *args, **kwargs)

    return _wrapped

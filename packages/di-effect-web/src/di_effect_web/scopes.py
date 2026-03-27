"""Request scope helpers for ASGI/WSGI integrations.

Responsibility: Adapt request scope helpers for ASGI/WSGI integrations.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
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

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.collections.pmap import PMap
from di_effect_core.collections.pmap import pmap
from di_effect_core.collections.pmap import to_pmap
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.scope.builder import context_builder
from di_effect_stdlib.headers import coerce_header_value
from di_effect_stdlib.headers import find_header_value
from di_effect_stdlib.headers import header_mapping_from
from di_effect_stdlib.headers import normalize_header_name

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
DEFAULT_REQUEST_ID_HEADER = 'x-request-id'
DEFAULT_USER_ID_HEADER = 'x-user-id'
DEFAULT_TRACE_ID_HEADER = 'x-trace-id'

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
    request_id = coerce_header_value(
        find_header_value(headers, request_id_header),
        field='request_id',
    )
    user_id = coerce_header_value(
        find_header_value(headers, user_id_header),
        field='user_id',
    )
    trace_id = coerce_header_value(
        find_header_value(headers, trace_id_header),
        field='trace_id',
    )
    return RequestContext(
        request_id=request_id,
        user_id=user_id,
        trace_id=trace_id,
        metadata=metadata or {},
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


@frozen
class RequestContext:
    """Minimal request context for web integrations.

    Attributes:
        request_id (Optional[str]): Stored request id.
        user_id (Optional[str]): Stored user id.
        trace_id (Optional[str]): Stored trace id.
        metadata (PMap[str, object]): Stored metadata.
    """

    request_id: Optional[str] = None
    user_id: Optional[str] = None
    trace_id: Optional[str] = None
    metadata: PMap[str, object] = field(factory=pmap, converter=to_pmap)

    def __attrs_post_init__(self) -> None:
        """Normalize identifiers after initialization."""
        if self.request_id is not None:
            request_id = normalize_non_empty_str(self.request_id, field='request_id')
            object.__setattr__(self, 'request_id', request_id)
        if self.user_id is not None:
            user_id = normalize_non_empty_str(self.user_id, field='user_id')
            object.__setattr__(self, 'user_id', user_id)
        if self.trace_id is not None:
            trace_id = normalize_non_empty_str(self.trace_id, field='trace_id')
            object.__setattr__(self, 'trace_id', trace_id)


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
    builder = context_builder(key, bindings)
    with builder.scope(context):
        yield context


def get_request_context(key: str = DEFAULT_REQUEST_KEY) -> Optional['RequestContext']:
    """Return the current RequestContext from the request scope.

    Args:
        key (str): Lookup key.

    Returns:
        Optional['RequestContext']: Computed result.
    """
    return context_builder(key).get()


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
    builder = context_builder(key, bindings)
    factory = None
    if context_factory is not None:
        ctx_factory = context_factory

        def factory(
            environ: Mapping[str, Any], *_args: Any, **_kwargs: Any
        ) -> Optional['RequestContext']:
            return ctx_factory(environ)

    return builder.wrap(app, context_factory=factory)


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
    builder = context_builder(key, bindings)
    factory = None
    if context_factory is not None:
        ctx_factory = context_factory

        def factory(
            scope: Mapping[str, Any], *_args: Any, **_kwargs: Any
        ) -> Optional['RequestContext']:
            return ctx_factory(scope)

    return builder.wrap_async(app, context_factory=factory)

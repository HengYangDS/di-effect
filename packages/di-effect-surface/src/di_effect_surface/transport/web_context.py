"""Web request-context adapter helpers.

Responsibility: adapt header and framework request payloads into InvocationContext values.
Usage: imported by the canonical web transport surface and framework-bound HTTP entrypoints.
Boundary: request-context extraction only; no scope binding or app wrapping.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_stdlib.interop.headers import header_mapping_from
from di_effect_stdlib.interop.headers import normalize_header_name
from di_effect_surface.context.invocation import DEFAULT_REQUEST_ID_KEY
from di_effect_surface.context.invocation import DEFAULT_TRACE_ID_KEY
from di_effect_surface.context.invocation import DEFAULT_USER_ID_KEY
from di_effect_surface.context.invocation import InvocationContext
from di_effect_surface.context.invocation import invocation_context_from_mapping

# ============================================================================
# Types and Constants
# ============================================================================

RequestContext = InvocationContext

# ============================================================================
# Public API
# ============================================================================


def request_context_from_headers(
    headers: Optional[Mapping[object, object]],
    *,
    request_id_header: str = DEFAULT_REQUEST_ID_KEY,
    user_id_header: str = DEFAULT_USER_ID_KEY,
    trace_id_header: str = DEFAULT_TRACE_ID_KEY,
    metadata: Optional[Mapping[str, object]] = None,
) -> RequestContext:
    """Build a RequestContext from a header mapping."""
    return invocation_context_from_mapping(
        headers,
        request_id_key=request_id_header,
        user_id_key=user_id_header,
        trace_id_key=trace_id_header,
        metadata=metadata,
    )


def request_context_from_asgi_scope(
    scope: Mapping[str, object],
    *,
    request_id_header: str = DEFAULT_REQUEST_ID_KEY,
    user_id_header: str = DEFAULT_USER_ID_KEY,
    trace_id_header: str = DEFAULT_TRACE_ID_KEY,
    metadata: Optional[Mapping[str, object]] = None,
) -> RequestContext:
    """Build a RequestContext from an ASGI scope."""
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
    environ: Mapping[str, object],
    *,
    request_id_header: str = DEFAULT_REQUEST_ID_KEY,
    user_id_header: str = DEFAULT_USER_ID_KEY,
    trace_id_header: str = DEFAULT_TRACE_ID_KEY,
    metadata: Optional[Mapping[str, object]] = None,
) -> RequestContext:
    """Build a RequestContext from a WSGI environ mapping."""

    def _get_wsgi_header(name: str) -> Optional[object]:
        key = 'HTTP_' + normalize_header_name(name).replace('-', '_').upper()
        return environ.get(key)

    headers = cast(
        Mapping[object, object],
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


def request_context_from_starlette_request(
    request: object,
    *,
    request_id_header: str = DEFAULT_REQUEST_ID_KEY,
    user_id_header: str = DEFAULT_USER_ID_KEY,
    trace_id_header: str = DEFAULT_TRACE_ID_KEY,
    metadata: Optional[Mapping[str, object]] = None,
) -> RequestContext:
    """Build a RequestContext from a Starlette/FastAPI request."""
    scope = getattr(request, 'scope', None)
    if isinstance(scope, Mapping):
        return request_context_from_asgi_scope(
            cast(Mapping[str, object], scope),
            request_id_header=request_id_header,
            user_id_header=user_id_header,
            trace_id_header=trace_id_header,
            metadata=metadata,
        )
    headers = header_mapping_from(getattr(request, 'headers', None))
    return request_context_from_headers(
        headers,
        request_id_header=request_id_header,
        user_id_header=user_id_header,
        trace_id_header=trace_id_header,
        metadata=metadata,
    )


def request_context_from_flask_request(
    request: object,
    *,
    request_id_header: str = DEFAULT_REQUEST_ID_KEY,
    user_id_header: str = DEFAULT_USER_ID_KEY,
    trace_id_header: str = DEFAULT_TRACE_ID_KEY,
    metadata: Optional[Mapping[str, object]] = None,
) -> RequestContext:
    """Build a RequestContext from a Flask request."""
    environ = getattr(request, 'environ', None)
    if isinstance(environ, Mapping):
        return request_context_from_wsgi_environ(
            cast(Mapping[str, object], environ),
            request_id_header=request_id_header,
            user_id_header=user_id_header,
            trace_id_header=trace_id_header,
            metadata=metadata,
        )
    headers = header_mapping_from(getattr(request, 'headers', None))
    return request_context_from_headers(
        headers,
        request_id_header=request_id_header,
        user_id_header=user_id_header,
        trace_id_header=trace_id_header,
        metadata=metadata,
    )

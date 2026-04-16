"""Framework adapter helpers for di-effect web integrations.

Responsibility: Adapt framework adapter helpers for di-effect web integrations.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional

from di_effect_core.runtime.invocation._headers import header_mapping_from
from di_effect_core.runtime.invocation.web.scopes import DEFAULT_REQUEST_ID_HEADER
from di_effect_core.runtime.invocation.web.scopes import DEFAULT_TRACE_ID_HEADER
from di_effect_core.runtime.invocation.web.scopes import DEFAULT_USER_ID_HEADER
from di_effect_core.runtime.invocation.web.scopes import RequestContext
from di_effect_core.runtime.invocation.web.scopes import request_context_from_asgi_scope
from di_effect_core.runtime.invocation.web.scopes import request_context_from_headers
from di_effect_core.runtime.invocation.web.scopes import request_context_from_wsgi_environ

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'request_context_from_starlette_request',
    'request_context_from_flask_request',
]

# ============================================================================
# Public API
# ============================================================================


def request_context_from_starlette_request(
    request: Any,
    *,
    request_id_header: str = DEFAULT_REQUEST_ID_HEADER,
    user_id_header: str = DEFAULT_USER_ID_HEADER,
    trace_id_header: str = DEFAULT_TRACE_ID_HEADER,
    metadata: Optional[Mapping[str, object]] = None,
) -> RequestContext:
    """Build a RequestContext from a Starlette/FastAPI request.

    Args:
        request (Any): Framework request object.
        request_id_header (str): Header name used to resolve request IDs.
        user_id_header (str): Header name used to resolve user IDs.
        trace_id_header (str): Header name used to resolve trace IDs.
        metadata (Optional[Mapping[str, object]]): Optional extra metadata to attach.

    Returns:
        RequestContext: Normalized request context for the incoming request.
    """
    scope = getattr(request, 'scope', None)
    if isinstance(scope, Mapping):
        return request_context_from_asgi_scope(
            scope,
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
    request: Any,
    *,
    request_id_header: str = DEFAULT_REQUEST_ID_HEADER,
    user_id_header: str = DEFAULT_USER_ID_HEADER,
    trace_id_header: str = DEFAULT_TRACE_ID_HEADER,
    metadata: Optional[Mapping[str, object]] = None,
) -> RequestContext:
    """Build a RequestContext from a Flask request.

    Args:
        request (Any): Framework request object.
        request_id_header (str): Header name used to resolve request IDs.
        user_id_header (str): Header name used to resolve user IDs.
        trace_id_header (str): Header name used to resolve trace IDs.
        metadata (Optional[Mapping[str, object]]): Optional extra metadata to attach.

    Returns:
        RequestContext: Normalized request context for the incoming request.
    """
    environ = getattr(request, 'environ', None)
    if isinstance(environ, Mapping):
        return request_context_from_wsgi_environ(
            environ,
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

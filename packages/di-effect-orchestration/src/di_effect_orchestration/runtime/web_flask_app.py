"""Shared WSGI app for the web_flask example surface.

Responsibility: Serve the minimal JSON endpoints exercised by examples and tooling smoke tests.
Usage: Import ``app`` into local WSGI runners or in-process probes.
Boundary: No CLI parsing, server lifecycle management, or external framework integration.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from typing_extensions import Protocol

# ============================================================================
# Types and Constants
# ============================================================================

_CONTENT_TYPE = 'application/json'
_OK = '200 OK'
_NOT_FOUND = '404 Not Found'
_METHOD_NOT_ALLOWED = '405 Method Not Allowed'
_Environ = Dict[str, Any]
_ExcInfo = Optional[Tuple[object, object, object]]
_Write = Callable[[bytes], object]

# ============================================================================
# Definition Support
# ============================================================================


class _StartResponse(Protocol):
    """WSGI start_response callback shape."""

    def __call__(
        self,
        status: str,
        response_headers: List[Tuple[str, str]],
        exc_info: _ExcInfo = None,
    ) -> _Write:
        """Start one WSGI response and return an optional body writer."""


# ============================================================================
# Public API
# ============================================================================


def app(environ: _Environ, start_response: _StartResponse) -> Iterable[bytes]:
    """Return one minimal WSGI app with health and metadata endpoints."""
    path = environ.get('PATH_INFO', '/')
    method = environ.get('REQUEST_METHOD', 'GET')

    if method != 'GET':
        status, headers, body = _json_response({'error': 'method_not_allowed'}, _METHOD_NOT_ALLOWED)
    elif path == '/health':
        status, headers, body = _json_response({'status': 'ok'}, _OK)
    elif path == '/':
        payload = {
            'request_id': environ.get('HTTP_X_REQUEST_ID'),
            'user_id': environ.get('HTTP_X_USER_ID'),
            'trace_id': environ.get('HTTP_X_TRACE_ID'),
            'universe': 'a_share',
            'service': 'factor_api',
            'metadata': {},
        }
        status, headers, body = _json_response(payload, _OK)
    else:
        status, headers, body = _json_response({'error': 'not_found'}, _NOT_FOUND)

    start_response(status, headers)
    return body


# ============================================================================
# Private Helpers
# ============================================================================


def _json_response(
    payload: Dict[str, object],
    status: str,
) -> Tuple[str, List[Tuple[str, str]], Iterable[bytes]]:
    """Build one WSGI JSON response."""
    body = json.dumps(payload).encode('utf-8')
    headers = [
        ('Content-Type', _CONTENT_TYPE),
        ('Content-Length', str(len(body))),
    ]
    return status, headers, (body,)

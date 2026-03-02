"""WSGI app for the web flask orchestration example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Tuple

from examples.orchestration._web_flask.constants import METHOD_NOT_ALLOWED
from examples.orchestration._web_flask.constants import NOT_FOUND
from examples.orchestration._web_flask.constants import OK
from examples.orchestration._web_flask.responses import _json_response

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
]

# ============================================================================
# Types and Constants
# ============================================================================

Environ = Dict[str, Any]
StartResponse = Callable[[str, List[Tuple[str, str]]], None]

# ============================================================================
# Public API
# ============================================================================


def app(environ: Environ, start_response: StartResponse) -> Iterable[bytes]:
    """Minimal WSGI app with health and metadata endpoints."""
    path = environ.get('PATH_INFO', '/')
    method = environ.get('REQUEST_METHOD', 'GET')

    if method != 'GET':
        status, headers, body = _json_response({'error': 'method_not_allowed'}, METHOD_NOT_ALLOWED)
    elif path == '/health':
        status, headers, body = _json_response({'status': 'ok'}, OK)
    elif path == '/':
        payload = {
            'request_id': environ.get('HTTP_X_REQUEST_ID'),
            'user_id': environ.get('HTTP_X_USER_ID'),
            'trace_id': environ.get('HTTP_X_TRACE_ID'),
            'universe': 'a_share',
            'service': 'factor_api',
            'metadata': {},
        }
        status, headers, body = _json_response(payload, OK)
    else:
        status, headers, body = _json_response({'error': 'not_found'}, NOT_FOUND)

    start_response(status, headers)
    return body

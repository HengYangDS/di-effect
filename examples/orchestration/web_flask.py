"""Solutions Layer: Minimal WSGI example for orchestration.

Architecture Layer: Solutions (Application Scenarios)
Scenario: WSGI health and metadata endpoint for factor services
Reference: ADR-035 (Orchestration adapter contract)

Run: python -m examples.orchestration.web_flask
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Iterable
from typing import Tuple

# ============================================================================
# Helpers
# ============================================================================


def _json_response(payload: dict, status: str) -> Tuple[str, list, Iterable[bytes]]:
    """Build a WSGI JSON response."""
    body = json.dumps(payload).encode('utf-8')
    headers = [
        ('Content-Type', _CONTENT_TYPE),
        ('Content-Length', str(len(body))),
    ]
    return status, headers, (body,)


# ============================================================================
# Constants
# ============================================================================

_CONTENT_TYPE = 'application/json'
_OK = '200 OK'
_NOT_FOUND = '404 Not Found'
_METHOD_NOT_ALLOWED = '405 Method Not Allowed'

# ============================================================================
# WSGI App
# ============================================================================


def app(environ, start_response):
    """Minimal WSGI app with health and metadata endpoints."""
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
# Main
# ============================================================================


def main() -> int:
    """Exercise the app without a server."""

    def _start(status, headers):
        print(f'Status: {status}')
        print(f'Headers: {dict(headers)}')

    for path in ('/health', '/'):
        environ = {'PATH_INFO': path, 'REQUEST_METHOD': 'GET'}
        if path == '/':
            environ.update(
                {
                    'HTTP_X_REQUEST_ID': 'req-demo',
                    'HTTP_X_USER_ID': 'user-demo',
                    'HTTP_X_TRACE_ID': 'trace-demo',
                }
            )
        body = b''.join(app(environ, _start))
        print(body.decode('utf-8'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

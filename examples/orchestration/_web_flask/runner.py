"""Runner for the web flask orchestration example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from examples.orchestration._web_flask.app import app

# ============================================================================
# Public API
# ============================================================================


def run_web_flask_demo() -> int:
    """Exercise the app without a server."""
    for path in ('/health', '/'):
        environ = _build_environ(path)
        body = b''.join(app(environ, _start))
        print(body.decode('utf-8'))
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _start(status, headers) -> None:
    print(f'Status: {status}')
    print(f'Headers: {dict(headers)}')


def _build_environ(path: str) -> Dict[str, str]:
    environ = {'PATH_INFO': path, 'REQUEST_METHOD': 'GET'}
    if path == '/':
        environ.update(
            {
                'HTTP_X_REQUEST_ID': 'req-demo',
                'HTTP_X_USER_ID': 'user-demo',
                'HTTP_X_TRACE_ID': 'trace-demo',
            }
        )
    return environ

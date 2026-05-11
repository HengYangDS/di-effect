"""Runner for the web flask orchestration example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_orchestration.runtime.web_flask_app import app
from examples._runtime.output import example_output

# ============================================================================
# Public API
# ============================================================================


def run_web_flask_demo() -> int:
    """Exercise the app without a server."""
    output = example_output('di-effect.examples.web_flask')
    for path in ('/health', '/'):
        environ = _build_environ(path)
        body = b''.join(app(environ, _start))
        output.block(body.decode('utf-8'))
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _start(status: object, headers: object) -> None:
    """Start."""
    output = example_output('di-effect.examples.web_flask')
    output.info('Status: {status}', status=status)
    output.info('Headers: {headers}', headers=dict(headers))


def _build_environ(path: str) -> Dict[str, str]:
    """Build environ."""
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

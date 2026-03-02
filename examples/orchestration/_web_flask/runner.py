"""Runner for the web flask orchestration example."""

# ============================================================================
# Imports
# ============================================================================

import functools
from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.orchestration._web_flask.app import app

# ============================================================================
# Public API
# ============================================================================


def run_web_flask_demo() -> int:
    """Exercise the app without a server."""
    output = _output()
    for path in ('/health', '/'):
        environ = _build_environ(path)
        body = b''.join(app(environ, _start))
        output.block(body.decode('utf-8'))
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _start(status, headers) -> None:
    """Start."""
    output = _output()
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


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.web_flask')

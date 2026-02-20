"""Solutions Layer: WSGI Web Service with DI.

Architecture Layer: Solutions (Application Scenarios)
Scenario: Building a WSGI web service with REQUEST scope
Reference: ADR-012 (DI boundaries), ADR-010 (Concurrency)

Run: python -m examples.solutions.web_services.wsgi_service
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Any
from typing import Dict
from typing import Iterable
from typing import Tuple
from wsgiref.simple_server import make_server

from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.result.helpers import is_result_instance
from di_effect_core.serde.core import safe_encode
from di_effect_web.scopes import RequestContext
from di_effect_web.scopes import get_request_context
from di_effect_web.scopes import request_context_from_wsgi_environ
from di_effect_web.scopes import wrap_wsgi_app

# ============================================================================
# Config
# ============================================================================

DEFAULT_UNIVERSE = 'a_share'
SERVICE_NAME = 'factor_api'

# ============================================================================
# Helpers
# ============================================================================


def _current_request_context() -> RequestContext:
    """Return current request context."""
    ctx = get_request_context()
    if ctx is None:
        raise RuntimeError('RequestContext missing')
    return ctx


def _payload_for_request(ctx: RequestContext) -> Dict[str, Any]:
    """Return payload for request."""
    return {
        'request_id': ctx.request_id,
        'user_id': ctx.user_id,
        'trace_id': ctx.trace_id,
        'universe': DEFAULT_UNIVERSE,
        'service': SERVICE_NAME,
        'metadata': safe_encode(dict(ctx.metadata)),
    }


def _handle_request(ctx: Inject[RequestContext]) -> Result[Exception, Dict[str, Any]]:
    """Return handle request."""
    return Result.success(_payload_for_request(ctx))


def _build_injector() -> Injector:
    """Build injector."""
    injector = Injector()
    injector.register(RequestContext, _current_request_context, scope=Scope.REQUEST)
    return injector


def _build_response(
    payload: Dict[str, Any], status: str
) -> Tuple[str, Iterable[Tuple[str, str]], bytes]:
    """Build response."""
    body = json.dumps(payload, sort_keys=True).encode('utf-8')
    headers = [
        ('Content-Type', 'application/json'),
        ('Content-Length', str(len(body))),
    ]
    return status, headers, body


def _app(environ, start_response):
    """Return app."""
    path = environ.get('PATH_INFO') or '/'
    if path == '/health':
        status, headers, body = _build_response({'status': 'ok'}, '200 OK')
        start_response(status, headers)
        return [body]

    result = _INJECTOR.run(_COMPUTATION)
    if is_result_instance(result) and result.is_failure():
        payload = {'error': safe_encode(result.error)}
        status = '500 Internal Server Error'
    else:
        payload = result.value if is_result_instance(result) else safe_encode(result)
        status = '200 OK'
    status, headers, body = _build_response(payload, status)
    start_response(status, headers)
    return [body]


def serve(host: str = '127.0.0.1', port: int = 8000) -> None:
    with make_server(host, port, app) as server:
        print(f'WSGI service running on http://{host}:{port}')
        server.serve_forever()


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    serve()

# ============================================================================
# Module State
# ============================================================================

_COMPUTATION = Computation.from_function(_handle_request)
_INJECTOR = _build_injector()
app = wrap_wsgi_app(_app, context_factory=request_context_from_wsgi_environ)

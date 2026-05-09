"""WSGI web-flask orchestration runtime.

Responsibility: run or smoke-test the shared WSGI factor service example.
Usage: import ``run`` from the package-owned CLI surface.
Boundary: service lifecycle and smoke probing only; CLI binding lives in ``cli/web_flask.py``.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from io import BytesIO
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast
from wsgiref.simple_server import make_server

from di_effect_orchestration.runtime.web_flask_app import app as wsgi_app
from di_effect_tooling.evidence.assumptions import record_assumption
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_sys_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_HTTP_OK = 200
DEFAULTS = RuntimeNamespace(host='127.0.0.1', port=8000, timeout=5.0)

# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace, *, root: Optional[Path] = None) -> int:
    """Run the WSGI service or its in-process smoke test."""
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root_path = Path(root).resolve() if root is not None else repo_root()
    apply_sys_path(root_path)
    evidence = EvidenceSession.from_args(
        root=root_path,
        args=args,
        log_name='wsgi-service.log',
        metadata={'tool': 'wsgi_service', 'smoke_test': bool(args.smoke_test)},
    )
    exit_code = 1
    try:
        if bool(args.smoke_test):
            record_assumption(
                evidence.evidence_dir,
                context='wsgi service smoke test',
                decision='exercise the shared WSGI app in process',
                alternatives=['start a socket-bound local service'],
                reason='keep the smoke deterministic and independent of free local ports',
            )
            health_status, health_body, root_status, root_body = _run_smoke_test(
                str(args.host),
                int(args.port),
                float(args.timeout),
            )
            evidence.emit(f'/health -> {health_status} {health_body}')
            evidence.emit(f'/ -> {root_status} {root_body}')
            exit_code = 0 if health_status == _HTTP_OK and root_status == _HTTP_OK else 1
        else:
            _serve_service(str(args.host), int(args.port), emit=evidence.emit)
            exit_code = 0
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        evidence.emit(f'ERROR: {exc}')
        exit_code = 1
    finally:
        finalize_evidence_run(
            evidence,
            'wsgi_service',
            exit_code=exit_code,
            extra={
                'smoke_test': bool(args.smoke_test),
                'host': str(args.host),
                'port': int(args.port),
            },
        )
    return exit_code


# ============================================================================
# Private Helpers
# ============================================================================


def _run_smoke_test(host: str, port: int, timeout: float) -> Tuple[int, str, int, str]:
    _ = host, port, timeout
    health_status, health_body = _request_wsgi('/health')
    root_status, root_body = _request_wsgi(
        '/',
        headers={
            'HTTP_X_REQUEST_ID': 'req-123',
            'HTTP_X_USER_ID': 'user-1',
            'HTTP_X_TRACE_ID': 'trace-9',
        },
    )
    return health_status, health_body, root_status, root_body


def _serve_service(host: str, port: int, *, emit: Callable[[str], object]) -> None:
    with make_server(host, port, cast(Any, wsgi_app)) as server:
        actual_host, actual_port = server.server_address[:2]
        emit(f'Serving WSGI service on {actual_host}:{actual_port}')
        server.serve_forever()


def _request_wsgi(path: str, *, headers: Optional[Dict[str, str]] = None) -> Tuple[int, str]:
    captured: Dict[str, object] = {'status': '500 Internal Server Error'}

    def _write_response_chunk(chunk: bytes) -> object:
        _ = chunk
        return None

    def _start_response(
        status: str,
        response_headers: List[Tuple[str, str]],
        exc_info: object = None,
    ) -> Callable[[bytes], object]:
        _ = exc_info
        captured['status'] = status
        captured['headers'] = response_headers
        return _write_response_chunk

    environ: Dict[str, Any] = {
        'REQUEST_METHOD': 'GET',
        'PATH_INFO': path,
        'SERVER_NAME': 'localhost',
        'SERVER_PORT': '0',
        'wsgi.version': (1, 0),
        'wsgi.url_scheme': 'http',
        'wsgi.input': BytesIO(b''),
        'wsgi.errors': sys.stderr,
        'wsgi.multithread': False,
        'wsgi.multiprocess': False,
        'wsgi.run_once': False,
    }
    environ.update(headers or {})
    body = b''.join(wsgi_app(environ, _start_response)).decode('utf-8')
    status_code = int(str(captured['status']).split()[0])
    return status_code, body

"""Run or smoke-test the WSGI service example with repo PYTHONPATH."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import threading
import time
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from typing import Optional
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._evidence import EVIDENCE_DIR_OPTION  # noqa: E402
from scripts._shared._evidence import EVIDENCE_TAG_OPTION  # noqa: E402
from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import record_assumption  # noqa: E402
from scripts._shared._evidence import validate_evidence_options  # noqa: E402
from scripts._shared._script_utils import build_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

app = typer.Typer(help='Run the WSGI example service.', add_completion=False)

DEFAULT_HOST = '127.0.0.1'
DEFAULT_PORT = 8000


def _apply_sys_path() -> None:
    pythonpath = build_pythonpath(repo_root())
    for entry in pythonpath.split(os.pathsep):
        if entry and entry not in sys.path:
            sys.path.insert(0, entry)


def _run_smoke_test(host: str, port: int, timeout: float) -> Tuple[int, str, int, str]:
    from wsgiref.simple_server import make_server

    from examples.web.web_service_wsgi import app

    stop = threading.Event()
    server = make_server(host, port, app)
    server.timeout = 0.1
    actual_port = server.server_port

    def serve() -> None:
        try:
            while not stop.is_set():
                server.handle_request()
        finally:
            server.server_close()

    thread = threading.Thread(target=serve)
    thread.start()

    time.sleep(0.2)

    health = urllib.request.urlopen(f'http://{host}:{actual_port}/health', timeout=timeout)
    health_status = health.status
    health_body = health.read().decode('utf-8')

    req = urllib.request.Request(
        f'http://{host}:{actual_port}/',
        headers={
            'x-request-id': 'req-123',
            'x-user-id': 'user-1',
            'x-trace-id': 'trace-9',
        },
    )
    root = urllib.request.urlopen(req, timeout=timeout)
    root_status = root.status
    root_body = root.read().decode('utf-8')

    stop.set()
    thread.join(timeout=2)
    if thread.is_alive():
        raise RuntimeError('WSGI server thread did not exit')

    return health_status, health_body, root_status, root_body


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    host: str = typer.Option(DEFAULT_HOST, '--host', help='Host to bind.'),
    port: int = typer.Option(DEFAULT_PORT, '--port', help='Port to bind.'),
    smoke_test: bool = typer.Option(False, '--smoke-test', help='Run smoke test and exit.'),
    timeout: float = typer.Option(2.0, '--timeout', help='HTTP timeout for smoke tests.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        host=host,
        port=port,
        smoke_test=smoke_test,
        timeout=timeout,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='wsgi-service.log',
        metadata={'tool': 'run_wsgi_service'},
    )
    _apply_sys_path()
    if args.host == DEFAULT_HOST and args.port == DEFAULT_PORT and evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='host/port not overridden',
            decision='use default host and port',
            alternatives=['--host', '--port'],
            reason='use standard local defaults without manual input',
        )

    if args.smoke_test:
        health_status, health_body, root_status, root_body = _run_smoke_test(
            args.host,
            args.port,
            args.timeout,
        )
        evidence.emit(f'/health -> {health_status} {health_body}')
        evidence.emit(f'/ -> {root_status} {root_body}')
        evidence.record_latest(
            'wsgi_service',
            extra={
                'status': 'success',
                'exit_code': 0,
                'smoke_test': True,
                'host': args.host,
                'port': args.port,
            },
        )
        evidence.close(status='success', exit_code=0)
        return 0

    from examples.web.web_service_wsgi import serve

    evidence.emit(f'Starting WSGI service on {args.host}:{args.port}')
    exit_code = 0
    try:
        serve(host=args.host, port=args.port)
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        exit_code = 1
        evidence.emit(f'WSGI service failed: {exc}')
        raise
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'wsgi_service',
            extra={
                'status': status,
                'exit_code': exit_code,
                'smoke_test': False,
                'host': args.host,
                'port': args.port,
            },
        )
        evidence.close(status=status, exit_code=exit_code)
    return exit_code


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

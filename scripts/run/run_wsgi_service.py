"""Run or smoke-test the WSGI service example with repo PYTHONPATH."""

# ============================================================================
# Imports
# ============================================================================

import threading
import time
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.defaults import resolve_default_bind_host
from di_effect_stdlib.config.defaults import resolve_default_port
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_int
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_sys_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


DEFAULT_HOST = get_env('DI_EFFECT_WSGI_HOST', default=resolve_default_bind_host())
DEFAULT_PORT = get_env_int('DI_EFFECT_WSGI_PORT', default=resolve_default_port(8000))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run the WSGI example service.', add_completion=False)

# Helpers


_DEFAULTS = SimpleNamespace(
    host=DEFAULT_HOST,
    port=DEFAULT_PORT,
    smoke_test=False,
    timeout=2.0,
    evidence_dir=None,
    evidence_tag=None,
)


@app.command()
def run(
    ctx: typer.Context,
    host: str = typer.Option(
        _DEFAULTS.host,
        '--host',
        help='Host to bind.',
    ),
    port: int = typer.Option(
        _DEFAULTS.port,
        '--port',
        help='Port to bind.',
    ),
    smoke_test: bool = typer.Option(
        _DEFAULTS.smoke_test,
        '--smoke-test',
        help='Run smoke test instead of serving.',
    ),
    timeout: float = typer.Option(
        _DEFAULTS.timeout,
        '--timeout',
        help='Smoke test timeout in seconds.',
    ),
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the WSGI example service or smoke test."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        host=host,
        port=port,
        smoke_test=smoke_test,
        timeout=timeout,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    return _run(args)


def _run(args: SimpleNamespace) -> int:
    """Execute the WSGI example service flow."""
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='wsgi-service.log',
        metadata={'tool': 'run_wsgi_service'},
    )
    apply_sys_path(root)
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


# ============================================================================
# Helpers
# ============================================================================


def _run_smoke_test(host: str, port: int, timeout: float) -> Tuple[int, str, int, str]:
    """Run smoke test."""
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

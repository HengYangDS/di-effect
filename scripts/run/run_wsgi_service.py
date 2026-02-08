"""Run or smoke-test the WSGI service example with repo PYTHONPATH."""

import argparse
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import build_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run the WSGI example service.')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--smoke-test', action='store_true')
    parser.add_argument('--timeout', type=float, default=2.0)
    return parser.parse_args()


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


def main() -> int:
    args = parse_args()
    _apply_sys_path()

    if args.smoke_test:
        health_status, health_body, root_status, root_body = _run_smoke_test(
            args.host,
            args.port,
            args.timeout,
        )
        print(f'/health -> {health_status} {health_body}')
        print(f'/ -> {root_status} {root_body}')
        return 0

    from examples.web.web_service_wsgi import serve

    serve(host=args.host, port=args.port)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

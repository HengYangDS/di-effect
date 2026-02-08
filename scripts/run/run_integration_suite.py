"""Run integration stack and connector tests."""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict
from typing import List

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import add_evidence_args  # noqa: E402
from scripts._shared._evidence import validate_evidence_args  # noqa: E402
from scripts._shared._script_utils import ensure_duckdb_path  # noqa: E402
from scripts._shared._script_utils import load_env_file  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._script_utils import resolve_env_file  # noqa: E402


def _compose_base_args(compose_file: Path, profiles: List[str]) -> List[str]:
    args = ['docker', 'compose', '-f', str(compose_file)]
    for profile in profiles:
        args.extend(['--profile', profile])
    return args


def _run(command: List[str], env: dict, cwd: Path) -> int:
    return subprocess.call(command, env=env, cwd=str(cwd))


def _parse_profiles(value: str) -> List[str]:
    tokens = []
    for part in value.split(','):
        part = part.strip()
        if part:
            tokens.append(part)
    return tokens


def _service_names(profiles: List[str]) -> List[str]:
    base = ['postgres', 'mysql', 'redis', 'rabbitmq', 'kafka']
    if 'heavy' in profiles:
        base.extend(['mssql', 'dolphindb'])
    return base


def _wait_for_services(project: str, services: List[str], timeout_s: int) -> bool:
    deadline = time.time() + timeout_s
    expected = {f'{project}-{service}-1' for service in services}
    while time.time() < deadline:
        try:
            output = subprocess.check_output(
                ['docker', 'ps', '--format', '{{.Names}}\t{{.Status}}'],
                universal_newlines=True,
            )
        except subprocess.CalledProcessError:
            time.sleep(2)
            continue
        status_map: Dict[str, str] = {}
        for line in output.splitlines():
            if '\t' not in line:
                continue
            name, status = line.split('\t', 1)
            status_map[name.strip()] = status.strip()

        missing = []
        pending = []
        for name in sorted(expected):
            status = status_map.get(name)
            if not status:
                missing.append(name)
                continue
            status_lower = status.lower()
            if 'unhealthy' in status_lower:
                return False
            if 'health: starting' in status_lower:
                pending.append(name)
                continue
            if not status_lower.startswith('up'):
                pending.append(name)

        if not missing and not pending:
            return True
        time.sleep(3)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description='Run integration stack and tests.')
    parser.add_argument('--env-file', default=None)
    parser.add_argument('--compose-file', default='tools/integration/docker-compose.integration.yml')
    parser.add_argument('--profile', default='heavy')
    parser.add_argument('--parallel-limit', default='1')
    parser.add_argument('--no-docker', action='store_true')
    parser.add_argument('--wait-timeout', type=int, default=120)
    parser.add_argument('--pytest-args', nargs='*', default=None)
    add_evidence_args(parser)
    args = parser.parse_args()
    validate_evidence_args(args, parser)

    root = repo_root()
    env = dict(os.environ)
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='integration-suite.log',
        metadata={'tool': 'run_integration_suite'},
    )
    env_file = resolve_env_file(root, args.env_file)
    if env_file:
        env.update(load_env_file(env_file))
        ensure_duckdb_path(env, root)

    profiles = _parse_profiles(args.profile)
    compose_file = Path(args.compose_file).resolve()

    if not args.no_docker:
        env['COMPOSE_PARALLEL_LIMIT'] = str(args.parallel_limit)
        base_args = _compose_base_args(compose_file, profiles)
        exit_code = evidence.run_command([*base_args, 'up', '-d'], env=env, cwd=root)
        if exit_code != 0:
            evidence.record_latest(
                'integration_suite',
                extra={'status': 'failed', 'exit_code': exit_code},
            )
            evidence.close(status='failed', exit_code=exit_code)
            return exit_code
        project = compose_file.parent.name
        if not _wait_for_services(project, _service_names(profiles), args.wait_timeout):
            evidence.record_latest(
                'integration_suite',
                extra={'status': 'failed', 'exit_code': 1},
            )
            evidence.close(status='failed', exit_code=1)
            return 1

    pytest_args = list(args.pytest_args or [])
    if not pytest_args:
        pytest_args = [
            '-n',
            '0',
            'tests/integration/test_connectors_integration.py',
        ]

    run_tests = root / 'scripts' / 'run' / 'run_tests.py'
    run_args = [
        sys.executable,
        str(run_tests),
        '--skip-registry-sync',
        '--no-coverage',
        '--pytest-args',
        *pytest_args,
    ]
    if evidence.evidence_dir:
        run_args.extend(['--evidence-dir', str(evidence.evidence_dir / 'tests')])
    exit_code = evidence.run_command(run_args, env=env, cwd=root)
    status = 'success' if exit_code == 0 else 'failed'
    evidence.record_latest(
        'integration_suite',
        extra={'status': status, 'exit_code': exit_code},
    )
    evidence.close(status=status, exit_code=exit_code)
    return exit_code


if __name__ == '__main__':
    raise SystemExit(main())

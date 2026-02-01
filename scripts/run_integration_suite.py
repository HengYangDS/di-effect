"""Run integration stack and connector tests."""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict
from typing import List


def _load_env_file(path: Path) -> Dict[str, str]:
    values: Dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key.strip()] = value.strip()
    return values


def _ensure_duckdb_path(env: Dict[str, str], root: Path) -> None:
    path = env.get('DI_EFFECT_IT_DUCKDB_PATH')
    if not path:
        return
    duckdb_path = Path(path)
    if not duckdb_path.is_absolute():
        duckdb_path = (root / duckdb_path).resolve()
        env['DI_EFFECT_IT_DUCKDB_PATH'] = str(duckdb_path)
    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    if not duckdb_path.exists():
        try:
            import duckdb  # type: ignore
        except Exception:
            duckdb_path.touch()
            return
        duckdb.connect(str(duckdb_path)).close()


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
    base = ['postgres', 'mysql', 'mongo', 'redis', 'rabbitmq', 'kafka']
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
                text=True,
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
    parser.add_argument('--compose-file', default='tools/docker-compose.integration.yml')
    parser.add_argument('--profile', default='heavy')
    parser.add_argument('--parallel-limit', default='1')
    parser.add_argument('--no-docker', action='store_true')
    parser.add_argument('--wait-timeout', type=int, default=120)
    parser.add_argument('--pytest-args', nargs='*', default=None)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    env_file = Path(args.env_file) if args.env_file else None
    if env_file is None:
        candidate = root / '.env.integration.local'
        env_file = candidate if candidate.exists() else root / '.env.integration.example'
    else:
        env_file = env_file.resolve()

    env = dict(os.environ)
    env.update(_load_env_file(env_file))
    _ensure_duckdb_path(env, root)

    profiles = _parse_profiles(args.profile)
    compose_file = Path(args.compose_file).resolve()

    if not args.no_docker:
        env['COMPOSE_PARALLEL_LIMIT'] = str(args.parallel_limit)
        base_args = _compose_base_args(compose_file, profiles)
        exit_code = _run([*base_args, 'up', '-d'], env, root)
        if exit_code != 0:
            return exit_code
        project = compose_file.parent.name
        if not _wait_for_services(project, _service_names(profiles), args.wait_timeout):
            return 1

    pytest_args = list(args.pytest_args or [])
    if not pytest_args:
        pytest_args = [
            '--no-cov',
            '-n',
            '0',
            'tests/integration/test_connectors_integration.py',
        ]

    run_tests = root / 'scripts' / 'run_tests.py'
    return _run(
        [sys.executable, str(run_tests), '--skip-registry-sync', '--pytest-args', *pytest_args],
        env,
        root,
    )


if __name__ == '__main__':
    raise SystemExit(main())

"""Manage the integration docker compose stack."""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import List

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



def _parse_profiles(value: str) -> List[str]:
    tokens = []
    for part in value.split(','):
        part = part.strip()
        if part:
            tokens.append(part)
    return tokens


def _compose_base_args(compose_file: Path, profiles: List[str]) -> List[str]:
    args = ['docker', 'compose', '-f', str(compose_file)]
    for profile in profiles:
        args.extend(['--profile', profile])
    return args


def _run(command: List[str], env: dict) -> int:
    return subprocess.call(command, env=env)


def main() -> int:
    parser = argparse.ArgumentParser(description='Manage integration docker compose stack.')
    parser.add_argument('action', choices=('up', 'down', 'ps', 'logs'))
    parser.add_argument('--compose-file', default='tools/integration/docker-compose.integration.yml')
    parser.add_argument('--profile', default='')
    parser.add_argument('--parallel-limit', default='1')
    parser.add_argument('--tail', default='200')
    args = parser.parse_args()

    compose_file = Path(args.compose_file).resolve()
    profiles = _parse_profiles(args.profile)

    env = dict(os.environ)
    if args.parallel_limit:
        env['COMPOSE_PARALLEL_LIMIT'] = str(args.parallel_limit)

    base_args = _compose_base_args(compose_file, profiles)

    if args.action == 'up':
        return _run([*base_args, 'up', '-d'], env)
    if args.action == 'down':
        return _run([*base_args, 'down', '--remove-orphans'], env)
    if args.action == 'ps':
        return _run([*base_args, 'ps'], env)
    if args.action == 'logs':
        return _run([*base_args, 'logs', '--tail', str(args.tail)], env)
    return 1


if __name__ == '__main__':
    raise SystemExit(main())

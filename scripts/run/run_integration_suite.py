"""Run integration stack and connector tests."""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._evidence import EvidenceSession
from scripts._shared._evidence import record_assumption
from scripts._shared._evidence import validate_evidence_options
from scripts._shared._script_utils import ensure_duckdb_path
from scripts._shared._script_utils import load_env_file
from scripts._shared._script_utils import repo_root
from scripts._shared._script_utils import resolve_env_file
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Run integration stack and tests.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


def _compose_base_args(compose_file: Path, profiles: List[str]) -> List[str]:
    """Internal helper for compose base args."""
    args = ['docker', 'compose', '-f', str(compose_file)]
    for profile in profiles:
        args.extend(['--profile', profile])
    return args


def _run(command: List[str], env: dict, cwd: Path) -> int:
    """Internal helper for run."""
    return subprocess.call(command, env=env, cwd=str(cwd))


def _parse_profiles(value: str) -> List[str]:
    """Parse profiles."""
    tokens = []
    for raw in value.split(','):
        item = raw.strip()
        if item:
            tokens.append(item)
    return tokens


def _service_names(profiles: List[str]) -> List[str]:
    """Internal helper for service names."""
    base = ['postgres', 'mysql', 'redis', 'rabbitmq', 'kafka']
    if 'heavy' in profiles:
        base.extend(['mssql', 'dolphindb'])
    return base


def _read_docker_status() -> Optional[Dict[str, str]]:
    """Internal helper for read docker status."""
    try:
        output = subprocess.check_output(
            ['docker', 'ps', '--format', '{{.Names}}\t{{.Status}}'],
            universal_newlines=True,
        )
    except subprocess.CalledProcessError:
        return None
    status_map: Dict[str, str] = {}
    for line in output.splitlines():
        if '\t' not in line:
            continue
        name, status = line.split('\t', 1)
        status_map[name.strip()] = status.strip()
    return status_map


def _evaluate_status(expected: set, status_map: Dict[str, str]) -> Tuple[bool, bool]:
    """Internal helper for evaluate status."""
    missing = []
    pending = []
    for name in sorted(expected):
        status = status_map.get(name)
        if not status:
            missing.append(name)
            continue
        status_lower = status.lower()
        if 'unhealthy' in status_lower:
            return False, True
        if 'health: starting' in status_lower:
            pending.append(name)
            continue
        if not status_lower.startswith('up'):
            pending.append(name)
    return (not missing and not pending), False


def _wait_for_services(
    project: str,
    services: List[str],
    timeout_s: int,
) -> bool:
    """Internal helper for wait for services."""
    deadline = time.time() + timeout_s
    expected = {f'{project}-{service}-1' for service in services}
    while time.time() < deadline:
        status_map = _read_docker_status()
        if status_map is None:
            time.sleep(2)
            continue
        ready, unhealthy = _evaluate_status(expected, status_map)
        if unhealthy:
            return False
        if ready:
            return True
        time.sleep(3)
    return False


_DEFAULTS = SimpleNamespace(
    env_file=None,
    compose_file='tools/integration/docker-compose.integration.yml',
    profile='heavy',
    parallel_limit='1',
    no_docker=False,
    wait_timeout=120,
    pytest_args=None,
    evidence_dir=None,
    evidence_tag=None,
)

PYTEST_ARGS_OPTION = typer.Option(
    _DEFAULTS.pytest_args,
    '--pytest-args',
    help='Additional pytest args (repeatable).',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    env_file: Optional[str] = typer.Option(
        _DEFAULTS.env_file,
        '--env-file',
        help='Environment file path.',
    ),
    compose_file: str = typer.Option(
        _DEFAULTS.compose_file,
        '--compose-file',
        help='Docker compose file path.',
    ),
    profile: str = typer.Option(
        _DEFAULTS.profile,
        '--profile',
        help='Comma-separated compose profiles.',
    ),
    parallel_limit: str = typer.Option(
        _DEFAULTS.parallel_limit,
        '--parallel-limit',
        help='Docker compose parallel limit.',
    ),
    no_docker: bool = typer.Option(
        _DEFAULTS.no_docker,
        '--no-docker',
        help='Skip docker compose operations.',
    ),
    wait_timeout: int = typer.Option(
        _DEFAULTS.wait_timeout,
        '--wait-timeout',
        help='Service readiness timeout in seconds.',
    ),
    pytest_args: Optional[List[str]] = PYTEST_ARGS_OPTION,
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
    args = SimpleNamespace(
        env_file=env_file,
        compose_file=compose_file,
        profile=profile,
        parallel_limit=parallel_limit,
        no_docker=no_docker,
        wait_timeout=wait_timeout,
        pytest_args=pytest_args,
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
    else:
        record_assumption(
            evidence.evidence_dir,
            context='integration env file not found',
            decision='use environment variables only',
            alternatives=['explicit --env-file'],
            reason='continue integration suite without blocking on env file discovery',
            revisit=True,
        )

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
        record_assumption(
            evidence.evidence_dir,
            context='pytest args not provided',
            decision='use default connector integration test selection',
            alternatives=['explicit --pytest-args'],
            reason='provide a stable default test target',
        )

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


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

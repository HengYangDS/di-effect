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
from scripts._shared._script_utils import ensure_duckdb_path  # noqa: E402
from scripts._shared._script_utils import load_env_file  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._script_utils import resolve_env_file  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402


def _compose_base_args(compose_file: Path, profiles: List[str]) -> List[str]:
    args = ['docker', 'compose', '-f', str(compose_file)]
    for profile in profiles:
        args.extend(['--profile', profile])
    return args


def _run(command: List[str], env: dict, cwd: Path) -> int:
    return subprocess.call(command, env=env, cwd=str(cwd))


def _parse_profiles(value: str) -> List[str]:
    tokens = []
    for raw in value.split(','):
        item = raw.strip()
        if item:
            tokens.append(item)
    return tokens


def _service_names(profiles: List[str]) -> List[str]:
    base = ['postgres', 'mysql', 'redis', 'rabbitmq', 'kafka']
    if 'heavy' in profiles:
        base.extend(['mssql', 'dolphindb'])
    return base


def _wait_for_services(  # noqa: C901
    project: str,
    services: List[str],
    timeout_s: int,
) -> bool:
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


app = typer.Typer(help='Run integration stack and tests.', add_completion=False)

PYTEST_ARGS_OPTION = typer.Option(None, '--pytest-args', help='Extra pytest arguments.')


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    env_file: Optional[str] = typer.Option(
        None, '--env-file', help='Env file for integration stack.'
    ),
    compose_file: str = typer.Option(
        'tools/integration/docker-compose.integration.yml',
        '--compose-file',
        help='Compose file to use.',
    ),
    profile: str = typer.Option('heavy', '--profile', help='Comma-separated compose profiles.'),
    parallel_limit: str = typer.Option(
        '1', '--parallel-limit', help='COMPOSE_PARALLEL_LIMIT override.'
    ),
    no_docker: bool = typer.Option(False, '--no-docker', help='Skip docker compose startup.'),
    wait_timeout: int = typer.Option(
        120, '--wait-timeout', help='Service wait timeout in seconds.'
    ),
    pytest_args: Optional[List[str]] = PYTEST_ARGS_OPTION,
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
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


if __name__ == '__main__':
    raise SystemExit(main())

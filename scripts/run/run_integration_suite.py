"""Run integration stack and connector tests."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.integration.compose import build_compose_base_args
from di_effect_tooling.integration.compose import parse_profiles
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env import ensure_duckdb_path
from di_effect_tooling.repo.env import load_runtime_env
from di_effect_tooling.repo.env import resolve_env_file_layers
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack.defaults import INTEGRATION_COMPOSE_REL
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    env_file=None,
    compose_file=INTEGRATION_COMPOSE_REL,
    profile='heavy',
    parallel_limit='1',
    no_docker=False,
    wait_timeout=120,
    pytest_args=None,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run integration stack and tests.', add_completion=False)

PYTEST_ARGS_OPTION = typer.Option(
    _DEFAULTS.pytest_args,
    '--pytest-args',
    help='Additional pytest args (repeatable).',
)

# Helpers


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
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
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
    return _run(args)


def _run(args: SimpleNamespace) -> int:
    """Execute the integration-suite workflow."""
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
    env, env_file = load_runtime_env(
        root=root,
        base_env=env,
        env_file=args.env_file,
        default_env_file=INTEGRATION_ENV_LOCAL_REL,
        require_existing_env_file=True,
        resolver=resolve_env_file_layers,
    )
    if env_file:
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

    profiles = parse_profiles(args.profile)
    compose_file = resolve_repo_path(root, str(args.compose_file))
    execute = make_evidence_execute(evidence)

    if not args.no_docker:
        env['COMPOSE_PARALLEL_LIMIT'] = str(args.parallel_limit)
        base_args = build_compose_base_args(compose_file, profiles)
        exit_code = run_labeled_command(
            'Starting integration stack',
            [*base_args, 'up', '-d'],
            cwd=root,
            env=env,
            emit=evidence.emit,
            execute=execute,
            emit_failure=False,
        )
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
    exit_code = run_labeled_command(
        'Running integration tests',
        run_args,
        cwd=root,
        env=env,
        emit=evidence.emit,
        execute=execute,
        emit_failure=False,
    )
    status = 'success' if exit_code == 0 else 'failed'
    evidence.record_latest(
        'integration_suite',
        extra={'status': status, 'exit_code': exit_code},
    )
    evidence.close(status=status, exit_code=exit_code)
    return exit_code


# ============================================================================
# Helpers
# ============================================================================


def _service_names(profiles: List[str]) -> List[str]:
    """Return service names."""
    base = ['postgres', 'mysql', 'redis', 'rabbitmq', 'kafka']
    if 'heavy' in profiles:
        base.extend(['mssql', 'dolphindb'])
    return base


def _read_docker_status() -> Optional[Dict[str, str]]:
    """Read docker status."""
    result = run_command(
        ['docker', 'ps', '--format', '{{.Names}}\t{{.Status}}'],
        capture_output=True,
    )
    if result.returncode != 0:
        return None
    output = result.stdout or ''
    status_map: Dict[str, str] = {}
    for line in output.splitlines():
        if '\t' not in line:
            continue
        name, status = line.split('\t', 1)
        status_map[name.strip()] = status.strip()
    return status_map


def _evaluate_status(expected: set, status_map: Dict[str, str]) -> Tuple[bool, bool]:
    """Return evaluate status."""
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
    """Return wait for services."""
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

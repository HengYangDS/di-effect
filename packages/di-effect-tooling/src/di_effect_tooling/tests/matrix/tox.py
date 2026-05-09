"""Package-owned Docker tox-matrix CLI and runtime.

Responsibility: expose the canonical Docker tox-matrix CLI,
execute the compatibility matrix, and write the JSON report.
Usage: invoke via `di-effect test tox-matrix`
or call `run(args)` from package workflows/tests.
Boundary: CLI binding plus matrix execution and report writing only.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.reporting import build_command_payload
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_output
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.workflow.opportunity.reporting import build_report_payload

# ============================================================================
# Types and Constants
# ============================================================================

SUPPORTED_VERSIONS: Sequence[str] = ('3.6', '3.7', '3.8', '3.9', '3.10', '3.11', '3.12', '3.13')
_VERSION_PARTS = 2
_PYTHON_MAJOR = 3
_MIN_SUPPORTED_MINOR = 6
DEFAULTS = RuntimeNamespace(
    versions=','.join(SUPPORTED_VERSIONS),
    report_path='var/reports/tests/tox_docker_matrix_report.json',
    pip_cache_dir='var/cache/pip/tox-docker-matrix',
    stop_on_failure=False,
    pull=False,
    timeout_seconds=2400,
    tox_extra_args=None,
    require_full_supported_set=True,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run tox env matrix inside Docker.', add_completion=False)

TOX_EXTRA_ARGS_OPTION = typer.Option(
    DEFAULTS.tox_extra_args,
    '--tox-extra-arg',
    help='Additional argument forwarded to tox (repeatable).',
)


@app.command('run')
def command(  # noqa: PLR0913
    ctx: typer.Context,
    versions: str = typer.Option(
        DEFAULTS.versions,
        '--versions',
        help='Comma-separated Python versions (for example: 3.8,3.9,3.10).',
    ),
    report_path: str = typer.Option(
        DEFAULTS.report_path,
        '--report-path',
        help='Output JSON report path.',
    ),
    pip_cache_dir: str = typer.Option(
        DEFAULTS.pip_cache_dir,
        '--pip-cache-dir',
        help='Host cache directory mounted to /root/.cache/pip in matrix containers.',
    ),
    stop_on_failure: bool = typer.Option(
        DEFAULTS.stop_on_failure,
        '--stop-on-failure',
        help='Stop matrix at first failed version.',
    ),
    pull: bool = typer.Option(
        DEFAULTS.pull,
        '--pull',
        help='Pull docker image before each run.',
    ),
    timeout_seconds: int = typer.Option(
        DEFAULTS.timeout_seconds,
        '--timeout-seconds',
        min=60,
        help='Timeout per matrix cell in seconds.',
    ),
    tox_extra_args: Optional[List[str]] = TOX_EXTRA_ARGS_OPTION,
    require_full_supported_set: bool = typer.Option(
        DEFAULTS.require_full_supported_set,
        '--require-full-supported-set/--allow-partial-set',
        help='Fail when versions do not exactly cover supported policy set.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run tox matrix in Docker containers."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace) -> int:
    """Run tox compatibility envs in Docker across supported Python versions."""
    versions = parse_versions(str(getattr(args, 'versions', DEFAULTS.versions)))
    root = repo_root()
    report_path = resolve_repo_path(root, str(getattr(args, 'report_path', DEFAULTS.report_path)))
    pip_cache_dir = resolve_repo_path(
        root,
        str(getattr(args, 'pip_cache_dir', DEFAULTS.pip_cache_dir)),
    )
    pip_cache_dir.mkdir(parents=True, exist_ok=True)
    if bool(getattr(args, 'require_full_supported_set', True)) and tuple(versions) != tuple(
        SUPPORTED_VERSIONS
    ):
        emit_line(f'Version set mismatch: expected={list(SUPPORTED_VERSIONS)} actual={versions}')
        report_path = write_json_mapping_output(
            root,
            getattr(args, 'report_path', DEFAULTS.report_path),
            build_report_payload(
                {},
                static_fields={
                    'ok': False,
                    'reason': 'supported_version_set_mismatch',
                    'expected_versions': list(SUPPORTED_VERSIONS),
                    'actual_versions': versions,
                    'records': [],
                },
            ),
        )
        return 1

    tox_extra_args = resolve_tox_extra_args(getattr(args, 'tox_extra_args', None))
    records: List[Dict[str, object]] = []
    for version in versions:
        tox_env = version_to_tox_env(version)
        pull_command = None
        pull_stdout = ''
        pull_stderr = ''
        if bool(getattr(args, 'pull', False)):
            pull_command = build_docker_pull_command(version=version)
            pull_result = run_command(
                pull_command,
                cwd=root,
                capture_output=True,
                check=False,
                timeout=float(getattr(args, 'timeout_seconds', DEFAULTS.timeout_seconds)),
            )
            pull_stdout = command_stdout(pull_result)
            pull_stderr = command_stderr(pull_result)
            if command_exit_code(pull_result) != 0:
                records.append(
                    build_command_payload(
                        pull_command,
                        command_exit_code(pull_result),
                        pull_stdout,
                        pull_stderr,
                        static_fields={
                            'python_version': version,
                            'tox_env': tox_env,
                            'stage': 'pull',
                        },
                    )
                )
                if bool(getattr(args, 'stop_on_failure', False)):
                    break
                continue

        command = build_docker_command(
            root=root,
            pip_cache_dir=pip_cache_dir,
            version=version,
            tox_env=tox_env,
            tox_extra_args=tox_extra_args,
        )
        emit_line(f'Running tox matrix cell version={version} env={tox_env}')
        result = run_command(
            command,
            cwd=root,
            capture_output=True,
            check=False,
            timeout=float(getattr(args, 'timeout_seconds', DEFAULTS.timeout_seconds)),
        )
        record = build_command_payload(
            command,
            command_exit_code(result),
            command_stdout(result),
            command_stderr(result),
            static_fields={
                'python_version': version,
                'tox_env': tox_env,
            },
        )
        if pull_command is not None:
            record['pull_command'] = pull_command
            record['pull_stdout'] = pull_stdout
            record['pull_stderr'] = pull_stderr
        records.append(record)
        if command_exit_code(result) != 0 and bool(getattr(args, 'stop_on_failure', False)):
            break

    failures = [item for item in records if int_value(item.get('exit_code'), default=1) != 0]
    payload = build_report_payload(
        {},
        static_fields={
            'ok': len(failures) == 0,
            'versions': versions,
            'records': records,
            'failed_versions': [item['python_version'] for item in failures],
        },
    )
    report_path = write_json_mapping_output(root, args.report_path, payload)
    emit_line(
        f'tox docker matrix finished: total={len(records)} failed={len(failures)} report={report_path}'
    )
    return 0 if not failures else 1


def parse_versions(raw: str) -> List[str]:
    """Parse a comma-separated version list while preserving stable order."""
    values: List[str] = []
    seen = set()
    for token in raw.replace(' ', ',').split(','):
        value = token.strip()
        if not value or value in seen:
            continue
        seen.add(value)
        values.append(value)
    if not values:
        raise typer.BadParameter('versions must include at least one Python version')
    for version in values:
        version_to_tox_env(version)
    return values


def resolve_tox_extra_args(raw: Optional[Sequence[str]]) -> List[str]:
    """Return tox extra args with the default coverage fail-under bypass."""
    values = list(raw or [])
    if '--' in values:
        return values
    return [*values, '--', '--no-cov-fail']


def version_to_tox_env(version: str) -> str:
    """Convert a Python version token into the canonical tox env name."""
    parts = version.split('.')
    if len(parts) != _VERSION_PARTS or not parts[0].isdigit() or not parts[1].isdigit():
        message = f'Invalid Python version token: {version}'
        raise typer.BadParameter(message)
    major = int(parts[0])
    minor = int(parts[1])
    if major != _PYTHON_MAJOR or minor < _MIN_SUPPORTED_MINOR:
        message = f'Unsupported Python version for tox matrix: {version}'
        raise typer.BadParameter(message)
    return f'py{major}{minor}'


def build_docker_command(
    *,
    root: Path,
    pip_cache_dir: Path,
    version: str,
    tox_env: str,
    tox_extra_args: Sequence[str],
) -> List[str]:
    """Build the docker run command for one tox matrix cell."""
    image = f'python:{version}'
    tox_args = ' '.join(shlex.quote(arg) for arg in tox_extra_args)
    pip_upgrade = (
        'python -m pip install --upgrade "pip<24"'
        if version in {'3.6', '3.7'}
        else 'python -m pip install --upgrade pip'
    )
    body = '\n'.join(
        [
            'set -euo pipefail',
            pip_upgrade,
            'python -m pip install -r .config/requirements/requirements-dev.txt',
            f'python -m tox -e {tox_env} --skip-missing-interpreters false {tox_args}'.strip(),
        ]
    )
    return [
        'docker',
        'run',
        '--rm',
        '--volume',
        f'{root}:/workspace',
        '--volume',
        f'{pip_cache_dir}:/root/.cache/pip',
        '--workdir',
        '/workspace',
        '--env',
        'PIP_CACHE_DIR=/root/.cache/pip',
        image,
        'bash',
        '-lc',
        body,
    ]


def build_docker_pull_command(*, version: str) -> List[str]:
    """Build the docker pull command for one tox matrix cell image."""
    return ['docker', 'pull', f'python:{version}']


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

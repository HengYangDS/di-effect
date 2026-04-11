"""Run tox compatibility envs in Docker across supported Python versions."""

# ============================================================================
# Imports
# ============================================================================

import json
import shlex
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
SUPPORTED_VERSIONS: Sequence[str] = ('3.6', '3.7', '3.8', '3.9', '3.10', '3.11', '3.12', '3.13')

_DEFAULTS = SimpleNamespace(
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
    _DEFAULTS.tox_extra_args,
    '--tox-extra-arg',
    help='Additional argument forwarded to tox (repeatable).',
)


@app.command()
def run(
    ctx: typer.Context,
    versions: str = typer.Option(
        _DEFAULTS.versions,
        '--versions',
        help='Comma-separated Python versions (for example: 3.8,3.9,3.10).',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Output JSON report path.',
    ),
    pip_cache_dir: str = typer.Option(
        _DEFAULTS.pip_cache_dir,
        '--pip-cache-dir',
        help='Host cache directory mounted to /root/.cache/pip in matrix containers.',
    ),
    stop_on_failure: bool = typer.Option(
        _DEFAULTS.stop_on_failure,
        '--stop-on-failure',
        help='Stop matrix at first failed version.',
    ),
    pull: bool = typer.Option(
        _DEFAULTS.pull,
        '--pull',
        help='Pull docker image before each run.',
    ),
    timeout_seconds: int = typer.Option(
        _DEFAULTS.timeout_seconds,
        '--timeout-seconds',
        min=60,
        help='Timeout per matrix cell in seconds.',
    ),
    tox_extra_args: Optional[List[str]] = TOX_EXTRA_ARGS_OPTION,
    require_full_supported_set: bool = typer.Option(
        _DEFAULTS.require_full_supported_set,
        '--require-full-supported-set/--allow-partial-set',
        help='Fail when versions do not exactly cover supported policy set.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run tox matrix in Docker containers."""
    args = SimpleNamespace(
        versions=versions,
        report_path=report_path,
        pip_cache_dir=pip_cache_dir,
        stop_on_failure=stop_on_failure,
        pull=pull,
        timeout_seconds=timeout_seconds,
        tox_extra_args=tox_extra_args,
        require_full_supported_set=require_full_supported_set,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run tox matrix in Docker."""
    versions = _parse_versions(str(args.versions))
    root = repo_root()
    report_path = resolve_repo_path(root, str(args.report_path))
    pip_cache_dir = resolve_repo_path(root, str(args.pip_cache_dir))
    pip_cache_dir.mkdir(parents=True, exist_ok=True)
    if bool(args.require_full_supported_set) and tuple(versions) != tuple(SUPPORTED_VERSIONS):
        emit_line(
            'Version set mismatch: expected={0} actual={1}'.format(
                list(SUPPORTED_VERSIONS),
                versions,
            )
        )
        _write_report(
            report_path,
            {
                'generated_at': _utc_now(),
                'ok': False,
                'reason': 'supported_version_set_mismatch',
                'expected_versions': list(SUPPORTED_VERSIONS),
                'actual_versions': versions,
                'records': [],
            },
        )
        return 1

    tox_extra_args = _resolve_tox_extra_args(args.tox_extra_args)
    records: List[Dict[str, object]] = []
    for version in versions:
        tox_env = _version_to_tox_env(version)
        pull_command = None
        pull_stdout = ''
        pull_stderr = ''
        if bool(args.pull):
            pull_command = _build_docker_pull_command(version=version)
            pull_result = run_command(
                pull_command,
                cwd=root,
                capture_output=True,
                check=False,
                timeout=float(args.timeout_seconds),
            )
            pull_stdout = str(pull_result.stdout or '')
            pull_stderr = str(pull_result.stderr or '')
            if int(pull_result.returncode) != 0:
                records.append(
                    {
                        'python_version': version,
                        'tox_env': tox_env,
                        'exit_code': int(pull_result.returncode),
                        'command': pull_command,
                        'stdout': pull_stdout,
                        'stderr': pull_stderr,
                        'stage': 'pull',
                    }
                )
                if bool(args.stop_on_failure):
                    break
                continue
        command = _build_docker_command(
            root=root,
            pip_cache_dir=pip_cache_dir,
            version=version,
            tox_env=tox_env,
            tox_extra_args=tox_extra_args,
        )
        emit_line('Running tox matrix cell version={0} env={1}'.format(version, tox_env))
        result = run_command(
            command,
            cwd=root,
            capture_output=True,
            check=False,
            timeout=float(args.timeout_seconds),
        )
        exit_code = int(result.returncode)
        record = {
            'python_version': version,
            'tox_env': tox_env,
            'exit_code': exit_code,
            'command': command,
            'stdout': str(result.stdout or ''),
            'stderr': str(result.stderr or ''),
        }
        if pull_command is not None:
            record['pull_command'] = pull_command
            record['pull_stdout'] = pull_stdout
            record['pull_stderr'] = pull_stderr
        records.append(record)
        if exit_code != 0 and bool(args.stop_on_failure):
            break

    failures = [item for item in records if int(item.get('exit_code', 1)) != 0]
    payload = {
        'generated_at': _utc_now(),
        'ok': len(failures) == 0,
        'versions': versions,
        'records': records,
        'failed_versions': [item['python_version'] for item in failures],
    }
    _write_report(report_path, payload)
    emit_line(
        'tox docker matrix finished: total={0} failed={1} report={2}'.format(
            len(records),
            len(failures),
            report_path,
        )
    )
    return 0 if not failures else 1


def _parse_versions(raw: str) -> List[str]:
    """Parse comma-separated version list and preserve order."""
    values: List[str] = []
    seen = set()
    for token in raw.replace(' ', ',').split(','):
        value = token.strip()
        if not value:
            continue
        if value in seen:
            continue
        seen.add(value)
        values.append(value)
    if not values:
        raise typer.BadParameter('versions must include at least one Python version')
    for version in values:
        _version_to_tox_env(version)
    return values


def _resolve_tox_extra_args(raw: Optional[Sequence[str]]) -> List[str]:
    """Return tox extra args with a default coverage fail-under bypass."""
    values = list(raw or [])
    if '--' in values:
        return values
    return [*values, '--', '--no-cov-fail']


def _version_to_tox_env(version: str) -> str:
    """Convert Python version into tox env name."""
    parts = version.split('.')
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        message = 'Invalid Python version token: {0}'.format(version)
        raise typer.BadParameter(message)
    major = int(parts[0])
    minor = int(parts[1])
    if major != 3 or minor < 6:
        message = 'Unsupported Python version for tox matrix: {0}'.format(version)
        raise typer.BadParameter(message)
    return 'py{0}{1}'.format(major, minor)


def _build_docker_command(
    *,
    root: Path,
    pip_cache_dir: Path,
    version: str,
    tox_env: str,
    tox_extra_args: Sequence[str],
) -> List[str]:
    """Build docker run command for one matrix cell."""
    image = 'python:{0}'.format(version)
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
            'python -m scripts.env.install_requirements --group dev --require-lock',
            'python -m tox -e {0} --skip-missing-interpreters false {1}'.format(
                tox_env, tox_args
            ).strip(),
        ]
    )
    return [
        'docker',
        'run',
        '--rm',
        '--volume',
        '{0}:/workspace'.format(root),
        '--volume',
        '{0}:/root/.cache/pip'.format(pip_cache_dir),
        '--workdir',
        '/workspace',
        '--env',
        'PIP_CACHE_DIR=/root/.cache/pip',
        image,
        'bash',
        '-lc',
        body,
    ]


def _build_docker_pull_command(*, version: str) -> List[str]:
    """Build docker pull command for one matrix cell image."""
    return ['docker', 'pull', 'python:{0}'.format(version)]


def _write_report(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON report payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

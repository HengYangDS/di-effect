"""Capture Docker runtime process inventory for autonomy governance."""

# ============================================================================
# Imports
# ============================================================================

import json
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
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_RUNTIME_PROCESS_INVENTORY_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import resolve_tools_env_cli_file
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_REQUIRED_SERVICES

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_CAPTURE_RUNTIME_PROCESS_INVENTORY_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/capture_runtime_process_inventory.toml')
_PROFILE_PKGDATA_REL = (
    'pkgdata',
    'profiles',
    'automation',
    'capture_runtime_process_inventory.toml',
)

_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)


def _optional_profile_text(value: object) -> Optional[str]:
    """Normalize one profile string field to ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


_DEFAULTS = SimpleNamespace(
    compose_file=_optional_profile_text(_PROFILE['defaults']['compose_file'])
    or AUTONOMY_COMPOSE_REL,
    env_file=_optional_profile_text(_PROFILE['defaults']['env_file']) or TOOLS_ENV_LOCAL_REL,
    project_name=_optional_profile_text(_PROFILE['defaults']['project_name'])
    or AUTONOMY_COMPOSE_PROJECT_NAME,
    services=_optional_profile_text(_PROFILE['defaults']['services'])
    or ','.join(AUTONOMY_REQUIRED_SERVICES),
    report_path=str(_PROFILE['defaults']['report_path'] or AUTONOMY_RUNTIME_PROCESS_INVENTORY_JSON),
    docker_timeout_seconds=int(_PROFILE['defaults']['docker_timeout_seconds']),
    max_processes_per_service=int(_PROFILE['defaults']['max_processes_per_service']),
    require_running=bool(_PROFILE['defaults']['require_running']),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Capture runtime process inventory from Docker services.', add_completion=False
)


@app.command()
def run(
    ctx: typer.Context,
    compose_file: str = typer.Option(_DEFAULTS.compose_file, '--compose-file'),
    env_file: str = typer.Option(_DEFAULTS.env_file, '--env-file'),
    project_name: str = typer.Option(_DEFAULTS.project_name, '--project-name'),
    services: str = typer.Option(
        _DEFAULTS.services,
        '--services',
        help='Comma-separated services to inspect.',
    ),
    report_path: str = typer.Option(_DEFAULTS.report_path, '--report-path'),
    docker_timeout_seconds: int = typer.Option(
        _DEFAULTS.docker_timeout_seconds,
        '--docker-timeout-seconds',
        min=5,
    ),
    max_processes_per_service: int = typer.Option(
        _DEFAULTS.max_processes_per_service,
        '--max-processes-per-service',
        min=1,
    ),
    require_running: bool = typer.Option(
        _DEFAULTS.require_running,
        '--require-running/--allow-missing-running',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Capture runtime process inventory and write JSON report."""
    args = SimpleNamespace(
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        services=services,
        report_path=report_path,
        docker_timeout_seconds=docker_timeout_seconds,
        max_processes_per_service=max_processes_per_service,
        require_running=require_running,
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
    """Capture process inventory and write report."""
    root = repo_root()
    compose_file = resolve_repo_path(root, str(args.compose_file))
    env_file = resolve_tools_env_cli_file(root, str(args.env_file))
    report_path = resolve_repo_path(root, str(args.report_path))
    timeout_seconds = int(args.docker_timeout_seconds)
    max_rows = int(args.max_processes_per_service)
    service_names = _parse_services(str(args.services))

    service_rows: Dict[str, Dict[str, object]] = {}
    for service_name in service_names:
        service_rows[service_name] = _collect_service_inventory(
            service_name=service_name,
            compose_file=compose_file,
            env_file=env_file,
            project_name=str(args.project_name),
            timeout_seconds=timeout_seconds,
            max_rows=max_rows,
        )

    non_running = [
        service_name
        for service_name, row in service_rows.items()
        if not bool(row.get('running', False))
    ]
    issues: List[str] = []
    if bool(args.require_running) and non_running:
        issues.append('required_services_not_running')
    for service_name, row in service_rows.items():
        if int(row.get('exec_exit_code', 0)) != 0 and bool(row.get('running')):
            issues.append('process_capture_failed:{0}'.format(service_name))

    payload = {
        'generated_at': _utc_now(),
        'compose_file': str(compose_file),
        'project_name': str(args.project_name),
        'services': service_names,
        'max_processes_per_service': max_rows,
        'require_running': bool(args.require_running),
        'all_services_running': not non_running,
        'non_running_services': non_running,
        'issues': issues,
        'service_inventory': service_rows,
    }
    _write_json(report_path, payload)
    emit_line(
        'Runtime process inventory captured: services={0} running={1} report={2}'.format(
            len(service_names),
            len(service_names) - len(non_running),
            report_path,
        )
    )
    return 0 if not issues else 1


def _collect_service_inventory(  # noqa: PLR0913
    *,
    service_name: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
    max_rows: int,
) -> Dict[str, object]:
    """Collect process inventory for one compose service."""
    status = {
        'service_name': service_name,
        'exists': False,
        'running': False,
        'container_id': '',
        'container_name': '',
        'state_status': 'missing',
        'health_status': 'unknown',
        'exec_exit_code': 0,
        'exec_error': '',
        'processes': [],
    }
    probe = _safe_run_command(
        [
            *_compose_base_args(
                compose_file=compose_file,
                env_file=env_file,
                project_name=project_name,
            ),
            'ps',
            '--all',
            '-q',
            service_name,
        ],
        timeout_seconds=timeout_seconds,
    )
    if int(probe.get('returncode', 1)) != 0:
        status['exec_exit_code'] = int(probe.get('returncode', 1))
        status['exec_error'] = str(probe.get('stderr') or probe.get('stdout') or '').strip()
        return status

    container_ids = [
        line.strip() for line in str(probe.get('stdout') or '').splitlines() if line.strip()
    ]
    if not container_ids:
        return status
    container_id = container_ids[0]
    status['container_id'] = container_id
    status['exists'] = True

    name_probe = _safe_run_command(
        ['docker', 'inspect', container_id, '--format', '{{.Name}}'],
        timeout_seconds=timeout_seconds,
    )
    if int(name_probe.get('returncode', 1)) == 0:
        status['container_name'] = str(name_probe.get('stdout') or '').strip().lstrip('/')

    inspect = _safe_run_command(
        ['docker', 'inspect', container_id, '--format', '{{json .State}}'],
        timeout_seconds=timeout_seconds,
    )
    if int(inspect.get('returncode', 1)) != 0:
        status['exec_exit_code'] = int(inspect.get('returncode', 1))
        status['exec_error'] = str(inspect.get('stderr') or inspect.get('stdout') or '').strip()
        return status
    raw_state = str(inspect.get('stdout') or '').strip()
    state_payload = _parse_json(raw_state)
    if isinstance(state_payload, dict):
        running = bool(state_payload.get('Running', False))
        health = state_payload.get('Health')
        health_status = 'none'
        if isinstance(health, dict):
            health_status = str(health.get('Status') or 'none')
        status['running'] = running
        status['state_status'] = str(
            state_payload.get('Status') or ('running' if running else 'unknown')
        )
        status['health_status'] = health_status

    if not bool(status.get('running')):
        return status

    proc_command = [
        *_compose_base_args(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
        ),
        'exec',
        '-T',
        service_name,
        'sh',
        '-lc',
        'ps -eo pid,ppid,comm,args',
    ]
    proc_result = _safe_run_command(proc_command, timeout_seconds=timeout_seconds)
    status['exec_exit_code'] = int(proc_result.get('returncode', 1))
    status['exec_error'] = str(proc_result.get('stderr') or '').strip()
    if int(proc_result.get('returncode', 1)) != 0:
        return status
    status['processes'] = _parse_ps_output(str(proc_result.get('stdout') or ''), max_rows=max_rows)
    return status


def _parse_ps_output(raw: str, *, max_rows: int) -> List[Dict[str, object]]:
    """Parse `ps -eo pid,ppid,comm,args` output."""
    rows: List[Dict[str, object]] = []
    for line in str(raw).splitlines():
        text = line.strip()
        if not text or text.lower().startswith('pid '):
            continue
        parts = text.split(None, 3)
        if len(parts) < 3:
            continue
        try:
            pid = int(parts[0])
        except ValueError:
            continue
        ppid = 0
        if len(parts) >= 2:
            try:
                ppid = int(parts[1])
            except ValueError:
                ppid = 0
        command = str(parts[2])
        argv = str(parts[3] if len(parts) >= 4 else parts[2])
        rows.append({'pid': pid, 'ppid': ppid, 'command': command, 'argv': argv})
        if len(rows) >= max_rows:
            break
    return rows


def _parse_services(raw: str) -> List[str]:
    """Parse comma-separated services into stable unique order."""
    out: List[str] = []
    for token in str(raw).split(','):
        value = token.strip()
        if value and value not in out:
            out.append(value)
    return out


def _compose_base_args(
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
) -> List[str]:
    """Build docker compose base args."""
    args = ['docker', 'compose', '--project-name', project_name, '-f', str(compose_file)]
    if env_file is not None and env_file.exists():
        args.extend(['--env-file', str(env_file)])
    return args


def _safe_run_command(
    command: Sequence[str],
    *,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Run command and return normalized output payload."""
    try:
        result = run_command(
            list(command),
            check=False,
            capture_output=True,
            timeout=float(timeout_seconds),
        )
    except OSError as exc:
        return {'returncode': 127, 'stdout': '', 'stderr': str(exc)}
    except Exception as exc:  # pragma: no cover - defensive
        return {'returncode': 1, 'stdout': '', 'stderr': str(exc)}
    return {
        'returncode': int(result.returncode),
        'stdout': str(result.stdout or ''),
        'stderr': str(result.stderr or ''),
    }


def _parse_json(raw: str) -> object:
    """Parse JSON defensively."""
    text = str(raw or '').strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except ValueError:
        return {}


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload to path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _utc_now() -> str:
    """Return UTC timestamp string."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

"""Manage Temporal shadow runtime for APScheduler-to-Temporal T1 migration."""

# ============================================================================
# Imports
# ============================================================================

import json
import time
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
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
VALID_ACTIONS = frozenset({'start', 'stop', 'restart', 'status', 'doctor', 'recover'})
_DEFAULT_REQUIRED_SERVICES = (
    'temporal-postgres',
    'temporal',
    'temporal-ui',
    'temporal-shadow-worker',
)

_DEFAULTS = SimpleNamespace(
    action='status',
    compose_file='tools/autonomy/docker-compose.temporal-shadow.yml',
    env_file='.config/env/tools/.env.tools.local',
    project_name='di-effect-temporal-shadow',
    required_services=','.join(_DEFAULT_REQUIRED_SERVICES),
    report_path='var/artifacts/autonomy/temporal_shadow_runtime_report.json',
    docker_timeout_seconds=120,
    require_running=True,
    require_healthy=True,
    probe_cluster_health=True,
)

app = typer.Typer(help='Manage Temporal shadow runtime in Docker.', add_completion=False)


# ============================================================================
# CLI
# ============================================================================


@app.command()
def run(
    ctx: typer.Context,
    action: str = typer.Argument(_DEFAULTS.action),
    compose_file: str = typer.Option(_DEFAULTS.compose_file, '--compose-file'),
    env_file: str = typer.Option(_DEFAULTS.env_file, '--env-file'),
    project_name: str = typer.Option(_DEFAULTS.project_name, '--project-name'),
    required_services: str = typer.Option(
        _DEFAULTS.required_services,
        '--required-services',
        help='Comma-separated services required for Temporal shadow runtime.',
    ),
    report_path: str = typer.Option(_DEFAULTS.report_path, '--report-path'),
    docker_timeout_seconds: int = typer.Option(
        _DEFAULTS.docker_timeout_seconds,
        '--docker-timeout-seconds',
        min=5,
    ),
    require_running: bool = typer.Option(_DEFAULTS.require_running, '--require-running'),
    require_healthy: bool = typer.Option(_DEFAULTS.require_healthy, '--require-healthy'),
    probe_cluster_health: bool = typer.Option(
        _DEFAULTS.probe_cluster_health,
        '--probe-cluster-health/--no-probe-cluster-health',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run Temporal shadow runtime action."""
    args = SimpleNamespace(
        action=action,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        required_services=required_services,
        report_path=report_path,
        docker_timeout_seconds=docker_timeout_seconds,
        require_running=require_running,
        require_healthy=require_healthy,
        probe_cluster_health=probe_cluster_health,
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
    """Run selected action and write report."""
    action = str(args.action).strip().lower()
    if action not in VALID_ACTIONS:
        raise typer.BadParameter(
            'action must be one of: start, stop, restart, status, doctor, recover'
        )

    root = repo_root()
    compose_file = _resolve_path(root, str(args.compose_file))
    env_file = _resolve_optional_path(root, str(args.env_file))
    report_path = _resolve_path(root, str(args.report_path))
    required_services = _resolve_required_services(raw=getattr(args, 'required_services', ''))
    timeout_seconds = int(args.docker_timeout_seconds)

    docker_probe = _probe_docker(timeout_seconds=timeout_seconds)
    issues: List[str] = []
    details: Dict[str, object] = {}
    exit_code = 0

    if not bool(docker_probe.get('available')):
        issues.append('docker_unavailable')
        exit_code = 1
    elif not compose_file.exists():
        issues.append('compose_file_missing')
        exit_code = 1
    else:
        details = _dispatch_action(
            root=root,
            action=action,
            compose_file=compose_file,
            env_file=env_file,
            project_name=str(args.project_name),
            required_services=required_services,
            timeout_seconds=timeout_seconds,
        )
        exit_code = int(details.get('exit_code', 1))
        issues.extend(list(details.get('issues') or []))

    status = {}
    cluster_health = {}
    if compose_file.exists() and bool(docker_probe.get('available')):
        status = _collect_status(
            compose_file=compose_file,
            env_file=env_file,
            project_name=str(args.project_name),
            required_services=required_services,
            timeout_seconds=timeout_seconds,
        )
        if bool(getattr(args, 'probe_cluster_health', True)):
            cluster_health = _probe_cluster_health(
                compose_file=compose_file,
                env_file=env_file,
                project_name=str(args.project_name),
                timeout_seconds=timeout_seconds,
            )
        if bool(args.require_running) and not bool(status.get('all_required_running')):
            issues.append('temporal_shadow_required_services_not_running')
            exit_code = max(exit_code, 1)
        if bool(args.require_healthy) and not bool(status.get('all_required_healthy')):
            issues.append('temporal_shadow_required_services_unhealthy')
            exit_code = max(exit_code, 1)
        if (
            action == 'doctor'
            and bool(getattr(args, 'probe_cluster_health', True))
            and bool(cluster_health.get('checked'))
            and not bool(cluster_health.get('healthy'))
        ):
            issues.append('temporal_shadow_cluster_health_unhealthy')
            exit_code = max(exit_code, 1)

    issues = _dedupe_items(issues)
    payload = {
        'generated_at': _utc_now(),
        'action': action,
        'exit_code': int(exit_code),
        'issues': issues,
        'compose_file': str(compose_file),
        'project_name': str(args.project_name),
        'required_services': required_services,
        'docker_probe': docker_probe,
        'details': details,
        'status': status,
        'cluster_health': cluster_health,
    }
    _write_json(report_path, payload)
    emit_line(
        'Temporal shadow action={0} exit_code={1} all_required_running={2} all_required_healthy={3} cluster_checked={4} cluster_healthy={5}'.format(
            action,
            exit_code,
            bool(status.get('all_required_running')),
            bool(status.get('all_required_healthy')),
            bool(cluster_health.get('checked')),
            bool(cluster_health.get('healthy')),
        )
    )
    return int(exit_code)


def _dispatch_action(  # noqa: PLR0913
    *,
    root: Path,
    action: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    required_services: Sequence[str],
    timeout_seconds: int,
) -> Dict[str, object]:
    """Dispatch lifecycle action."""
    if action == 'start':
        up = _docker_up(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            service_names=required_services,
            timeout_seconds=timeout_seconds,
        )
        if int(up.get('exit_code', 1)) != 0:
            return up
        ready = _wait_for_ready(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            required_services=required_services,
            timeout_seconds=timeout_seconds,
            require_healthy=True,
        )
        if not bool(ready.get('ready')):
            return {
                'exit_code': 1,
                'issues': ['temporal_shadow_start_not_ready'],
                'details': {'up': up, 'ready': ready},
            }
        return {'exit_code': 0, 'issues': [], 'details': {'up': up, 'ready': ready}}

    if action == 'stop':
        return _docker_down(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )

    if action == 'restart':
        down = _docker_down(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )
        if int(down.get('exit_code', 1)) != 0:
            return {
                'exit_code': 1,
                'issues': ['temporal_shadow_restart_down_failed'],
                'details': down,
            }
        up = _docker_up(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            service_names=required_services,
            timeout_seconds=timeout_seconds,
        )
        if int(up.get('exit_code', 1)) != 0:
            return {'exit_code': 1, 'issues': ['temporal_shadow_restart_up_failed'], 'details': up}
        ready = _wait_for_ready(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            required_services=required_services,
            timeout_seconds=timeout_seconds,
            require_healthy=True,
        )
        if not bool(ready.get('ready')):
            return {
                'exit_code': 1,
                'issues': ['temporal_shadow_restart_not_ready'],
                'details': {'down': down, 'up': up, 'ready': ready},
            }
        return {'exit_code': 0, 'issues': [], 'details': {'down': down, 'up': up, 'ready': ready}}

    if action == 'recover':
        down = _docker_down(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )
        if int(down.get('exit_code', 1)) != 0:
            return {
                'exit_code': 1,
                'issues': ['temporal_shadow_recover_down_failed'],
                'details': down,
            }
        up = _docker_up(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            service_names=required_services,
            timeout_seconds=timeout_seconds,
        )
        if int(up.get('exit_code', 1)) != 0:
            return {'exit_code': 1, 'issues': ['temporal_shadow_recover_up_failed'], 'details': up}
        ready = _wait_for_ready(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            required_services=required_services,
            timeout_seconds=timeout_seconds,
            require_healthy=True,
        )
        if not bool(ready.get('ready')):
            return {
                'exit_code': 1,
                'issues': ['temporal_shadow_recover_not_ready'],
                'details': {'down': down, 'up': up, 'ready': ready},
            }
        return {'exit_code': 0, 'issues': [], 'details': {'down': down, 'up': up, 'ready': ready}}

    status = _collect_status(
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        required_services=required_services,
        timeout_seconds=timeout_seconds,
    )
    code = 0 if bool(status.get('all_required_running')) else 1
    issues = [] if code == 0 else ['temporal_shadow_required_services_not_running']
    if action == 'doctor' and not bool(status.get('all_required_healthy')):
        code = 1
        issues.append('temporal_shadow_required_services_unhealthy')
    return {'exit_code': code, 'issues': _dedupe_items(issues), 'details': status}


def _collect_status(
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    required_services: Sequence[str],
    timeout_seconds: int,
) -> Dict[str, object]:
    """Collect aggregate status for Temporal shadow services."""
    service_statuses: Dict[str, Dict[str, object]] = {}
    for service_name in required_services:
        service_statuses[service_name] = _collect_service_status(
            service_name=service_name,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )
    missing = [name for name, row in service_statuses.items() if not bool(row.get('exists'))]
    non_running = [name for name, row in service_statuses.items() if not bool(row.get('running'))]
    unhealthy = [name for name, row in service_statuses.items() if not bool(row.get('healthy'))]
    return {
        'required_services': list(required_services),
        'service_statuses': service_statuses,
        'missing_required_services': missing,
        'non_running_required_services': non_running,
        'unhealthy_required_services': unhealthy,
        'all_required_running': bool(service_statuses) and not non_running,
        'all_required_healthy': bool(service_statuses) and not unhealthy,
    }


def _collect_service_status(  # noqa: PLR0913
    *,
    service_name: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Collect per-service compose status."""
    status = {
        'service_name': service_name,
        'container_id': '',
        'container_name': '',
        'exists': False,
        'running': False,
        'healthy': False,
        'state_status': 'missing',
        'health_status': 'unknown',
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
        return status
    container_ids = [
        line.strip() for line in str(probe.get('stdout') or '').splitlines() if line.strip()
    ]
    if not container_ids:
        return status
    container_id = container_ids[0]
    status['container_id'] = container_id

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
        return status
    raw = str(inspect.get('stdout') or '').strip()
    try:
        payload = json.loads(raw) if raw else {}
    except ValueError:
        payload = {}
    running = bool(payload.get('Running'))
    health = payload.get('Health') or {}
    health_status = str(health.get('Status') or 'none')
    status.update(
        {
            'exists': True,
            'running': running,
            'healthy': running and health_status in {'healthy', 'none'},
            'state_status': str(payload.get('Status') or ('running' if running else 'unknown')),
            'health_status': health_status,
        }
    )
    return status


def _probe_cluster_health(  # noqa: PLR0913
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Probe Temporal cluster health via CLI with tolerant fallback."""
    command = [
        *_compose_base_args(
            compose_file=compose_file, env_file=env_file, project_name=project_name
        ),
        'exec',
        '-T',
        'temporal',
        'tctl',
        '--address',
        'temporal:7233',
        'cluster',
        'health',
    ]
    result = _safe_run_command(command, timeout_seconds=timeout_seconds)
    stdout = str(result.get('stdout') or '').strip()
    stderr = str(result.get('stderr') or '').strip()
    combined = '{0}\n{1}'.format(stdout, stderr).lower()
    code = int(result.get('returncode', 1))
    if code == 0:
        return {
            'checked': True,
            'healthy': 'serving' in combined or not bool(stderr),
            'not_applicable': False,
            'reason': '',
            'command': command,
            'stdout': stdout,
            'stderr': stderr,
            'returncode': code,
        }

    missing_cli = (
        ('not found' in combined)
        or ('no such file' in combined)
        or ('executable file not found' in combined)
    )
    if missing_cli:
        return {
            'checked': False,
            'healthy': False,
            'not_applicable': True,
            'reason': 'tctl_unavailable',
            'command': command,
            'stdout': stdout,
            'stderr': stderr,
            'returncode': code,
        }
    return {
        'checked': True,
        'healthy': False,
        'not_applicable': False,
        'reason': 'cluster_health_check_failed',
        'command': command,
        'stdout': stdout,
        'stderr': stderr,
        'returncode': code,
    }


def _wait_for_ready(  # noqa: PLR0913
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    required_services: Sequence[str],
    timeout_seconds: int,
    require_healthy: bool,
) -> Dict[str, object]:
    """Poll until required services are ready."""
    timeout = max(1, int(timeout_seconds))
    deadline = time.monotonic() + float(timeout)
    last_status: Dict[str, object] = {}
    while True:
        last_status = _collect_status(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            required_services=required_services,
            timeout_seconds=timeout,
        )
        if bool(last_status.get('all_required_running')) and (
            not require_healthy or bool(last_status.get('all_required_healthy'))
        ):
            return {'ready': True, 'status': last_status}
        if time.monotonic() >= deadline:
            break
        time.sleep(2.0)
    return {'ready': False, 'status': last_status}


def _docker_up(  # noqa: PLR0913
    *,
    root: Path,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    service_names: Sequence[str],
    timeout_seconds: int,
) -> Dict[str, object]:
    """Run docker compose up for Temporal shadow stack."""
    services = [str(item).strip() for item in service_names if str(item).strip()]
    if not services:
        return {'exit_code': 1, 'issues': ['temporal_shadow_services_missing']}
    command = [
        *_compose_base_args(
            compose_file=compose_file, env_file=env_file, project_name=project_name
        ),
        'up',
        '-d',
        '--remove-orphans',
        *services,
    ]
    result = _safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    code = int(result.get('returncode', 1))
    return {
        'exit_code': code,
        'issues': [] if code == 0 else ['temporal_shadow_compose_up_failed'],
        'command': command,
        'stdout': result.get('stdout', ''),
        'stderr': result.get('stderr', ''),
    }


def _docker_down(
    *,
    root: Path,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Run docker compose down for Temporal shadow stack."""
    command = [
        *_compose_base_args(
            compose_file=compose_file, env_file=env_file, project_name=project_name
        ),
        'down',
        '--remove-orphans',
    ]
    result = _safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    code = int(result.get('returncode', 1))
    return {
        'exit_code': code,
        'issues': [] if code == 0 else ['temporal_shadow_compose_down_failed'],
        'command': command,
        'stdout': result.get('stdout', ''),
        'stderr': result.get('stderr', ''),
    }


def _probe_docker(*, timeout_seconds: int) -> Dict[str, object]:
    """Probe docker daemon and compose availability."""
    docker_path = find_executable('docker')
    if not docker_path:
        return {'available': False, 'compose_available': False, 'reason': 'docker_not_found'}
    compose = _safe_run_command(['docker', 'compose', 'version'], timeout_seconds=timeout_seconds)
    info = _safe_run_command(['docker', 'info'], timeout_seconds=timeout_seconds)
    compose_available = int(compose.get('returncode', 1)) == 0
    daemon_ready = int(info.get('returncode', 1)) == 0
    return {
        'available': compose_available and daemon_ready,
        'compose_available': compose_available,
        'reason': '' if compose_available and daemon_ready else 'docker_unavailable',
        'docker_path': docker_path,
    }


def _resolve_required_services(*, raw: object) -> List[str]:
    """Resolve required service list with defaults."""
    candidates: List[str] = []
    if isinstance(raw, str):
        candidates.extend(token.strip() for token in raw.split(','))
    elif isinstance(raw, (list, tuple, set)):
        for item in raw:
            candidates.extend(str(item).strip().split(','))
    if not candidates:
        candidates = list(_DEFAULT_REQUIRED_SERVICES)
    ordered: List[str] = []
    for candidate in candidates:
        normalized = str(candidate).strip()
        if normalized and normalized not in ordered:
            ordered.append(normalized)
    for service in _DEFAULT_REQUIRED_SERVICES:
        if service not in ordered:
            ordered.append(service)
    return ordered


def _compose_base_args(
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
) -> List[str]:
    """Build docker compose base arguments."""
    args = ['docker', 'compose', '--project-name', project_name, '-f', str(compose_file)]
    if env_file is not None and env_file.exists():
        args.extend(['--env-file', str(env_file)])
    return args


def _safe_run_command(
    command: List[str],
    *,
    cwd: Optional[Path] = None,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Run subprocess safely and capture output."""
    try:
        result = run_command(
            command,
            cwd=cwd,
            capture_output=True,
            check=False,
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


def _resolve_path(root: Path, value: str) -> Path:
    """Resolve absolute or repo-relative path."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _resolve_optional_path(root: Path, value: str) -> Optional[Path]:
    """Resolve optional path."""
    text = str(value).strip()
    if not text:
        return None
    return _resolve_path(root, text)


def _dedupe_items(items: Sequence[str]) -> List[str]:
    """Return stable deduplicated list."""
    deduped: List[str] = []
    for item in items:
        if item not in deduped:
            deduped.append(item)
    return deduped


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


if __name__ == '__main__':
    raise SystemExit(run_app(app))

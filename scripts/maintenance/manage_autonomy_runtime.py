"""Unified autonomy runtime manager with Docker-only execution semantics."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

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
from scripts.maintenance import manage_autonomy_service

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_CORE_ACTIONS = {'start', 'stop', 'restart', 'status', 'doctor', 'recover', 'reap-orphans'}
_STARTUP_ACTIONS = {'enable-startup', 'disable-startup', 'startup-status'}
VALID_ACTIONS = frozenset(_CORE_ACTIONS | _STARTUP_ACTIONS)
VALID_RUNTIMES = frozenset({'auto', 'docker'})

_DEFAULTS = SimpleNamespace(
    action='status',
    runtime='auto',
    compose_file='tools/autonomy/docker-compose.autonomy-dev.yml',
    env_file='.config/env/tools/.env.tools.local',
    project_name='di-effect-autonomy',
    service_name='runtime',
    report_path='var/artifacts/autonomy/autonomy_runtime_report.json',
    state_path='var/tools/autonomy/runtime/runtime_state.json',
    max_heartbeat_age_seconds=300,
    require_running=False,
    require_healthy=False,
    require_orphan_free=True,
    require_ci_emulation=True,
    require_startup=False,
    strict_audit=False,
    cleanup_mcp=False,
    force=True,
    exclusive=True,
    build=False,
    docker_timeout_seconds=60,
    scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
    python_executable='',
    platform='auto',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage autonomy runtime in Docker-only mode.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    action: str = typer.Argument(_DEFAULTS.action),
    runtime: str = typer.Option(_DEFAULTS.runtime, '--runtime'),
    compose_file: str = typer.Option(_DEFAULTS.compose_file, '--compose-file'),
    env_file: str = typer.Option(_DEFAULTS.env_file, '--env-file'),
    project_name: str = typer.Option(_DEFAULTS.project_name, '--project-name'),
    service_name: str = typer.Option(_DEFAULTS.service_name, '--service-name'),
    report_path: str = typer.Option(_DEFAULTS.report_path, '--report-path'),
    state_path: str = typer.Option(_DEFAULTS.state_path, '--state-path'),
    max_heartbeat_age_seconds: int = typer.Option(
        _DEFAULTS.max_heartbeat_age_seconds,
        '--max-heartbeat-age-seconds',
        min=1,
    ),
    require_running: bool = typer.Option(_DEFAULTS.require_running, '--require-running'),
    require_healthy: bool = typer.Option(_DEFAULTS.require_healthy, '--require-healthy'),
    require_orphan_free: bool = typer.Option(
        _DEFAULTS.require_orphan_free,
        '--require-orphan-free/--allow-orphans',
    ),
    require_ci_emulation: bool = typer.Option(
        _DEFAULTS.require_ci_emulation,
        '--require-ci-emulation/--allow-missing-ci-emulation',
    ),
    require_startup: bool = typer.Option(_DEFAULTS.require_startup, '--require-startup'),
    strict_audit: bool = typer.Option(_DEFAULTS.strict_audit, '--strict-audit'),
    cleanup_mcp: bool = typer.Option(_DEFAULTS.cleanup_mcp, '--cleanup-mcp'),
    force: bool = typer.Option(_DEFAULTS.force, '--force/--no-force'),
    exclusive: bool = typer.Option(_DEFAULTS.exclusive, '--exclusive/--no-exclusive'),
    build: bool = typer.Option(_DEFAULTS.build, '--build/--no-build'),
    docker_timeout_seconds: int = typer.Option(
        _DEFAULTS.docker_timeout_seconds,
        '--docker-timeout-seconds',
        min=5,
    ),
    scheduler_args: str = typer.Option(_DEFAULTS.scheduler_args, '--scheduler-args'),
    python_executable: str = typer.Option(_DEFAULTS.python_executable, '--python-executable'),
    platform: str = typer.Option(_DEFAULTS.platform, '--platform'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run unified autonomy runtime action."""
    args = SimpleNamespace(
        action=action,
        runtime=runtime,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        service_name=service_name,
        report_path=report_path,
        state_path=state_path,
        max_heartbeat_age_seconds=max_heartbeat_age_seconds,
        require_running=require_running,
        require_healthy=require_healthy,
        require_orphan_free=require_orphan_free,
        require_ci_emulation=require_ci_emulation,
        require_startup=require_startup,
        strict_audit=strict_audit,
        cleanup_mcp=cleanup_mcp,
        force=force,
        exclusive=exclusive,
        build=build,
        docker_timeout_seconds=docker_timeout_seconds,
        scheduler_args=scheduler_args,
        python_executable=python_executable,
        platform=platform,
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
    """Dispatch runtime action."""
    action = str(args.action).strip().lower()
    runtime_requested = str(args.runtime).strip().lower()
    if action not in VALID_ACTIONS:
        raise typer.BadParameter(
            'action must be one of: start, stop, restart, status, doctor, recover, reap-orphans, enable-startup, disable-startup, startup-status'
        )
    if runtime_requested not in VALID_RUNTIMES:
        raise typer.BadParameter('runtime must be one of: auto, docker')

    root = repo_root()
    compose_file = _resolve_path(root, str(args.compose_file))
    env_file = _resolve_optional_path(root, str(args.env_file))
    report_path = _resolve_path(root, str(args.report_path))
    state_path = _resolve_path(root, str(args.state_path))
    docker_probe = _probe_docker(timeout_seconds=int(args.docker_timeout_seconds))
    runtime_selected, fallback_reason = _resolve_runtime(
        action=action,
        docker_probe=docker_probe,
    )

    result = _dispatch_action(
        root=root,
        action=action,
        runtime_selected=runtime_selected,
        runtime_requested=runtime_requested,
        compose_file=compose_file,
        env_file=env_file,
        docker_probe=docker_probe,
        args=args,
    )

    local_status = _collect_local_status(
        max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds)
    )
    docker_status = _collect_docker_status(
        service_name=str(args.service_name),
        compose_file=compose_file,
        env_file=env_file,
        project_name=str(args.project_name),
        timeout_seconds=int(args.docker_timeout_seconds),
    )
    issues = list(result.get('issues') or [])
    exit_code = int(result.get('exit_code', 1))
    if (
        bool(args.exclusive)
        and bool(local_status.get('running'))
        and bool(docker_status.get('running'))
    ):
        issues.append('exclusive_runtime_conflict_local_and_docker_running')

    host_windows_scheduler_tasks = (
        manage_autonomy_service._inspect_windows_scheduler_tasks()
    )  # noqa: SLF001
    docker_ci_toolchain = _collect_docker_ci_toolchain_status(
        root=root,
        runtime_selected=runtime_selected,
        docker_status=docker_status,
        service_name=str(args.service_name),
        compose_file=compose_file,
        env_file=env_file,
        project_name=str(args.project_name),
        timeout_seconds=int(args.docker_timeout_seconds),
    )
    if (
        action == 'doctor'
        and bool(args.require_orphan_free)
        and bool(host_windows_scheduler_tasks.get('supported', False))
    ):
        if int(host_windows_scheduler_tasks.get('query_exit_code', 0)) != 0:
            issues.append('host_windows_scheduler_task_query_failed')
            exit_code = max(exit_code, 1)
        elif bool(host_windows_scheduler_tasks.get('detected')):
            issues.append('host_windows_scheduler_tasks_detected')
            exit_code = max(exit_code, 1)
    if (
        action == 'doctor'
        and runtime_selected == 'docker'
        and bool(args.require_ci_emulation)
        and bool(docker_status.get('running'))
    ):
        if not bool(docker_ci_toolchain.get('checked')):
            issues.append('docker_ci_emulation_probe_failed')
            exit_code = max(exit_code, 1)
        elif not bool(docker_ci_toolchain.get('ci_emulation_ready')):
            issues.append('docker_ci_emulation_not_ready')
            exit_code = max(exit_code, 1)
    if action in {'status', 'doctor'}:
        selected = docker_status if runtime_selected == 'docker' else local_status
        if bool(args.require_running) and not bool(selected.get('running')):
            issues.append('require_running_failed')
            exit_code = max(exit_code, 1)
        if bool(args.require_healthy) and not bool(selected.get('healthy')):
            issues.append('require_healthy_failed')
            exit_code = max(exit_code, 2)

    payload = {
        'generated_at': _utc_now(),
        'action': action,
        'requested_runtime': runtime_requested,
        'selected_runtime': runtime_selected,
        'fallback_reason': fallback_reason,
        'exit_code': exit_code,
        'issues': issues,
        'docker_probe': docker_probe,
        'runtime_result': result,
        'local_status': local_status,
        'docker_status': docker_status,
        'docker_ci_toolchain': docker_ci_toolchain,
        'host_windows_scheduler_tasks': host_windows_scheduler_tasks,
    }
    _write_json(report_path, payload)
    _write_json(
        state_path,
        {
            'updated_at': _utc_now(),
            'last_action': action,
            'requested_runtime': runtime_requested,
            'selected_runtime': runtime_selected,
            'fallback_reason': fallback_reason,
            'last_exit_code': exit_code,
            'local_running': bool(local_status.get('running')),
            'docker_running': bool(docker_status.get('running')),
        },
    )
    emit_line(
        'Autonomy runtime action={0} runtime={1} exit_code={2} local_running={3} docker_running={4}'.format(
            action,
            runtime_selected,
            exit_code,
            local_status.get('running'),
            docker_status.get('running'),
        )
    )
    return exit_code


def _resolve_runtime(
    *,
    action: str,
    docker_probe: Dict[str, object],
) -> Tuple[str, str]:
    """Resolve selected runtime and fallback reason."""
    if action in _STARTUP_ACTIONS:
        return 'local', 'startup_actions_are_host_local_only'

    if bool(docker_probe.get('available')):
        return 'docker', ''
    return 'docker', str(docker_probe.get('reason') or 'docker_unavailable')


def _dispatch_action(  # noqa: PLR0913
    *,
    root: Path,
    action: str,
    runtime_selected: str,
    runtime_requested: str,
    compose_file: Path,
    env_file: Optional[Path],
    docker_probe: Dict[str, object],
    args: SimpleNamespace,
) -> Dict[str, object]:
    """Dispatch runtime action to selected control-plane."""
    if (
        runtime_selected == 'docker'
        and not bool(docker_probe.get('available'))
        and action in _CORE_ACTIONS
    ):
        return {
            'exit_code': 1,
            'issues': ['docker_runtime_requested_but_unavailable'],
            'details': {'docker_probe': docker_probe},
        }

    if runtime_selected == 'local':
        if action not in _STARTUP_ACTIONS:
            return {
                'exit_code': 1,
                'issues': ['local_runtime_forbidden_docker_only_policy'],
                'details': {
                    'action': action,
                    'runtime_selected': runtime_selected,
                    'runtime_requested': runtime_requested,
                },
            }
        if (
            bool(args.exclusive)
            and action in {'start', 'restart'}
            and bool(docker_probe.get('available'))
        ):
            _docker_down(
                root=root,
                compose_file=compose_file,
                env_file=env_file,
                project_name=str(args.project_name),
                timeout_seconds=int(args.docker_timeout_seconds),
            )
        return _dispatch_local(action=action, args=args)

    if bool(args.exclusive) and action in {'start', 'restart'}:
        _dispatch_local(action='stop', args=args)
        _dispatch_local(action='reap-orphans', args=args)

    return _dispatch_docker(
        root=root,
        action=action,
        compose_file=compose_file,
        env_file=env_file,
        project_name=str(args.project_name),
        service_name=str(args.service_name),
        timeout_seconds=int(args.docker_timeout_seconds),
        build=bool(args.build),
        compose_available=bool(docker_probe.get('compose_available', False)),
        args=args,
        runtime_requested=runtime_requested,
    )


def _dispatch_local(*, action: str, args: SimpleNamespace) -> Dict[str, object]:
    """Dispatch action to existing local autonomy control-plane."""
    defaults = dict(vars(manage_autonomy_service._DEFAULTS))  # noqa: SLF001
    local_args = SimpleNamespace(**defaults)
    local_args.action = action
    local_args.scheduler_args = str(args.scheduler_args)
    local_args.python_executable = str(args.python_executable)
    local_args.platform = str(args.platform)
    local_args.max_heartbeat_age_seconds = int(args.max_heartbeat_age_seconds)
    local_args.require_running = bool(args.require_running)
    local_args.require_healthy = bool(args.require_healthy)
    local_args.require_orphan_free = bool(args.require_orphan_free)
    local_args.require_startup = bool(args.require_startup)
    local_args.strict_audit = bool(args.strict_audit)
    local_args.cleanup_mcp = bool(args.cleanup_mcp)
    local_args.force = bool(args.force)
    code = int(manage_autonomy_service._run(local_args))  # noqa: SLF001
    return {'exit_code': code, 'issues': [] if code == 0 else ['local_control_plane_failed']}


def _dispatch_docker(  # noqa: PLR0913
    *,
    root: Path,
    action: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    service_name: str,
    timeout_seconds: int,
    build: bool,
    compose_available: bool,
    args: SimpleNamespace,
    runtime_requested: str,
) -> Dict[str, object]:
    """Dispatch action to docker runtime."""
    if not compose_file.exists():
        return {
            'exit_code': 1,
            'issues': ['compose_file_missing'],
            'details': {'compose_file': str(compose_file), 'requested_runtime': runtime_requested},
        }

    if action in _STARTUP_ACTIONS:
        return _dispatch_local(action=action, args=args)

    lifecycle_actions = {'start', 'stop', 'restart', 'recover'}
    if action in lifecycle_actions and not compose_available:
        return {
            'exit_code': 1,
            'issues': ['docker_compose_unavailable_for_lifecycle_action'],
            'details': {'action': action, 'requested_runtime': runtime_requested},
        }

    if action == 'start':
        return _docker_up(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            service_name=service_name,
            build=build,
            timeout_seconds=timeout_seconds,
        )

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
                'issues': ['docker_down_failed_during_restart'],
                'details': {'down': down},
            }
        return _docker_up(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            service_name=service_name,
            build=build,
            timeout_seconds=timeout_seconds,
        )

    if action == 'status':
        status = _collect_docker_status(
            service_name=service_name,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )
        code = 0
        if bool(args.require_running) and not bool(status.get('running')):
            code = 1
        if bool(args.require_healthy) and not bool(status.get('healthy')):
            code = max(code, 2)
        return {
            'exit_code': code,
            'issues': [] if code == 0 else ['docker_status_requirements_failed'],
            'details': status,
        }

    if action == 'reap-orphans':
        status = _collect_docker_status(
            service_name=service_name,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )
        if not bool(status.get('running')):
            return {'exit_code': 0, 'issues': [], 'details': {'message': 'container_not_running'}}
        result = _docker_exec_autonomy_service(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            service_name=service_name,
            timeout_seconds=timeout_seconds,
            action='reap-orphans',
            args=args,
        )
        if int(result.get('exit_code', 1)) != 0:
            result['issues'] = ['docker_reap_orphans_failed']
        return result

    if action == 'doctor':
        status = _collect_docker_status(
            service_name=service_name,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )
        issues: List[str] = []
        if bool(args.require_running) and not bool(status.get('running')):
            issues.append('docker_runtime_not_running')
        if bool(args.require_healthy) and not bool(status.get('healthy')):
            issues.append('docker_runtime_unhealthy')
        inner = {'exit_code': 0, 'stdout': '', 'stderr': ''}
        if bool(status.get('running')):
            inner = _docker_exec_autonomy_service(
                root=root,
                compose_file=compose_file,
                env_file=env_file,
                project_name=project_name,
                service_name=service_name,
                timeout_seconds=timeout_seconds,
                action='doctor',
                args=args,
            )
            if int(inner.get('exit_code', 1)) != 0:
                issues.append('docker_runtime_inner_doctor_failed')
        if bool(args.require_orphan_free) and bool(status.get('orphan_containers')):
            issues.append('docker_runtime_orphan_containers_detected')
        return {
            'exit_code': 0 if not issues else 1,
            'issues': issues,
            'details': {'status': status, 'inner_doctor': inner},
        }

    down = _docker_down(
        root=root,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        timeout_seconds=timeout_seconds,
    )
    if int(down.get('exit_code', 1)) != 0:
        return {'exit_code': 1, 'issues': ['docker_recover_down_failed'], 'details': {'down': down}}
    up = _docker_up(
        root=root,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        service_name=service_name,
        build=build,
        timeout_seconds=timeout_seconds,
    )
    if int(up.get('exit_code', 1)) != 0:
        return {'exit_code': 1, 'issues': ['docker_recover_up_failed'], 'details': {'up': up}}
    doctor = _docker_exec_autonomy_service(
        root=root,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        service_name=service_name,
        timeout_seconds=timeout_seconds,
        action='doctor',
        args=args,
    )
    code = int(doctor.get('exit_code', 1))
    return {
        'exit_code': code,
        'issues': [] if code == 0 else ['docker_recover_doctor_failed'],
        'details': {'down': down, 'up': up, 'doctor': doctor},
    }


def _collect_local_status(*, max_heartbeat_age_seconds: int) -> Dict[str, object]:
    """Collect local scheduler status snapshot."""
    try:
        return manage_autonomy_service._scheduler_status(  # noqa: SLF001
            max_heartbeat_age_seconds=max_heartbeat_age_seconds
        )
    except Exception as exc:  # pragma: no cover - defensive
        return {'running': False, 'healthy': False, 'status_error': str(exc)}


def _probe_docker(*, timeout_seconds: int) -> Dict[str, object]:
    """Probe docker daemon and compose availability."""
    docker_path = find_executable('docker')
    if not docker_path:
        return {
            'available': False,
            'compose_available': False,
            'reason': 'docker_not_found',
            'docker_path': '',
        }
    compose = _safe_run_command(['docker', 'compose', 'version'], timeout_seconds=timeout_seconds)
    compose_available = int(compose.get('returncode', 1)) == 0
    info = _safe_run_command(['docker', 'info'], timeout_seconds=timeout_seconds)
    if int(info.get('returncode', 1)) != 0:
        return {
            'available': False,
            'compose_available': compose_available,
            'reason': 'docker_daemon_unreachable',
            'docker_path': docker_path,
            'compose_stderr': compose.get('stderr', ''),
            'info_stderr': info.get('stderr', ''),
        }
    return {
        'available': True,
        'compose_available': compose_available,
        'reason': '' if compose_available else 'docker_compose_unavailable',
        'docker_path': docker_path,
        'compose_version': (str(compose.get('stdout') or '').strip() if compose_available else ''),
        'compose_stderr': str(compose.get('stderr') or ''),
    }


def _collect_docker_status(
    *,
    service_name: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Collect docker runtime status by compose service + inspect."""
    status = {
        'service_name': service_name,
        'container_name': '',
        'container_id': '',
        'compose_file': str(compose_file),
        'exists': False,
        'running': False,
        'healthy': False,
        'state_status': 'missing',
        'health_status': 'unknown',
        'orphan_containers': [],
        'compose_ps': '',
    }
    compose_ps = _safe_run_command(
        [
            *_compose_base_args(
                compose_file=compose_file,
                env_file=env_file,
                project_name=project_name,
            ),
            'ps',
            '--all',
        ],
        timeout_seconds=timeout_seconds,
    )
    output = str(compose_ps.get('stdout') or '')
    status['compose_ps'] = output.strip()
    if int(compose_ps.get('returncode', 1)) == 0:
        status['orphan_containers'] = _parse_orphans(output)

    container_id_probe = _safe_run_command(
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
    if int(container_id_probe.get('returncode', 1)) != 0:
        return status

    container_ids = [
        line.strip() for line in str(container_id_probe.get('stdout') or '').splitlines() if line.strip()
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


def _collect_docker_ci_toolchain_status(
    *,
    root: Path,
    runtime_selected: str,
    docker_status: Dict[str, object],
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    service_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Collect CI-emulation toolchain readiness from running docker runtime."""
    if runtime_selected != 'docker':
        return {
            'checked': False,
            'reason': 'runtime_not_docker',
            'ci_emulation_ready': False,
            'availability': {},
        }
    if not bool(docker_status.get('running')):
        return {
            'checked': False,
            'reason': 'container_not_running',
            'ci_emulation_ready': False,
            'availability': {},
        }

    probe_code = (
        'import json, os, shutil;'
        "tools=['act','docker','just','node','npm','npx','gitlab-ci-local','glci','actionlint','yq','fd','mypy','ty'];"
        'availability={name: bool(shutil.which(name)) for name in tools};'
        "sock='/var/run/docker.sock';"
        'socket_exists=os.path.exists(sock);'
        'socket_rw=os.access(sock, os.R_OK | os.W_OK);'
        "gitlab_available=availability.get('gitlab-ci-local') or availability.get('glci') or availability.get('npx');"
        "data={'checked': True, 'availability': availability, 'docker_socket_path': sock, 'docker_socket_exists': socket_exists, 'docker_socket_rw': socket_rw, 'gitlab_ci_local_available': bool(gitlab_available)};"
        "data['act_ready']=bool(availability.get('act') and availability.get('docker') and socket_rw);"
        "data['gitlab_ready']=bool(data['gitlab_ci_local_available'] and availability.get('docker') and socket_rw);"
        "data['type_gates_ready']=bool(availability.get('mypy') and availability.get('ty'));"
        "data['ci_emulation_ready']=bool(data['act_ready'] and data['gitlab_ready']);"
        'print(json.dumps(data, ensure_ascii=True))'
    )
    command = [
        *_compose_base_args(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
        ),
        'exec',
        '-T',
        service_name,
        'python',
        '-c',
        probe_code,
    ]
    result = _safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    if int(result.get('returncode', 1)) != 0:
        return {
            'checked': False,
            'reason': 'docker_compose_exec_failed',
            'ci_emulation_ready': False,
            'availability': {},
            'command': command,
            'stderr': result.get('stderr', ''),
            'stdout': result.get('stdout', ''),
        }
    raw = str(result.get('stdout') or '').strip()
    if not raw:
        return {
            'checked': False,
            'reason': 'empty_probe_output',
            'ci_emulation_ready': False,
            'availability': {},
            'command': command,
        }
    try:
        payload = json.loads(raw.splitlines()[-1])
    except ValueError:
        return {
            'checked': False,
            'reason': 'invalid_probe_json',
            'ci_emulation_ready': False,
            'availability': {},
            'command': command,
            'stdout': raw,
        }
    if not isinstance(payload, dict):
        return {
            'checked': False,
            'reason': 'invalid_probe_payload',
            'ci_emulation_ready': False,
            'availability': {},
            'command': command,
        }
    payload['command'] = command
    return payload


def _parse_orphans(output: str) -> List[str]:
    """Parse docker compose ps output for orphan hints."""
    rows: List[str] = []
    for raw in str(output).splitlines():
        if 'orphan' in raw.lower() and raw.strip():
            rows.append(raw.strip())
    return rows


def _docker_up(  # noqa: PLR0913
    *,
    root: Path,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    service_name: str,
    build: bool,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Start docker runtime."""
    command = [
        *_compose_base_args(
            compose_file=compose_file, env_file=env_file, project_name=project_name
        ),
        'up',
        '-d',
        '--remove-orphans',
    ]
    if build:
        command.append('--build')
    command.append(service_name)
    result = _safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    code = int(result.get('returncode', 1))
    payload = {
        'exit_code': code,
        'issues': [] if code == 0 else ['docker_compose_up_failed'],
        'command': command,
        'stdout': result.get('stdout', ''),
        'stderr': result.get('stderr', ''),
    }
    if code == 0:
        prune = _safe_run_command(
            [
                sys.executable,
                '-m',
                'scripts.maintenance.prune_autonomy_dangling_images',
                '--mode',
                'prune',
                '--project-name',
                project_name,
            ],
            cwd=root,
            timeout_seconds=timeout_seconds,
        )
        payload['post_up_prune'] = prune
        if int(prune.get('returncode', 1)) != 0:
            payload['exit_code'] = 1
            payload['issues'] = ['docker_post_up_image_prune_failed']
    return payload


def _docker_down(
    *,
    root: Path,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Stop docker runtime."""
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
        'issues': [] if code == 0 else ['docker_compose_down_failed'],
        'command': command,
        'stdout': result.get('stdout', ''),
        'stderr': result.get('stderr', ''),
    }


def _docker_exec_autonomy_service(
    *,
    root: Path,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    service_name: str,
    timeout_seconds: int,
    action: str,
    args: SimpleNamespace,
) -> Dict[str, object]:
    """Execute manage_autonomy_service inside runtime service."""
    command = [
        *_compose_base_args(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
        ),
        'exec',
        '-T',
        service_name,
        'python',
        '-m',
        'scripts.maintenance.manage_autonomy_service',
        action,
        '--max-heartbeat-age-seconds',
        str(int(args.max_heartbeat_age_seconds)),
        '--force' if bool(args.force) else '--no-force',
    ]
    if bool(args.require_running):
        command.append('--require-running')
    if bool(args.require_healthy):
        command.append('--require-healthy')
    if bool(args.require_orphan_free):
        command.append('--require-orphan-free')
    else:
        command.append('--allow-orphans')
    if bool(args.require_startup):
        command.append('--require-startup')
    if bool(args.strict_audit):
        command.append('--strict-audit')
    if bool(args.cleanup_mcp):
        command.append('--cleanup-mcp')

    result = _safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    return {
        'exit_code': int(result.get('returncode', 1)),
        'command': command,
        'stdout': result.get('stdout', ''),
        'stderr': result.get('stderr', ''),
    }


def _compose_base_args(
    *, compose_file: Path, env_file: Optional[Path], project_name: str
) -> List[str]:
    """Build docker compose base args."""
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


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload."""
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

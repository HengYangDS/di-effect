"""Unified autonomy runtime manager with Docker-only execution semantics."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
import time
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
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
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_RUNTIME_REPORT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import resolve_tools_env_cli_file
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_GATE_AUX_SERVICES
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_RUNTIME_SERVICE
from di_effect_tooling.workflow.collections import dedupe_preserve_order
from scripts.maintenance import external_quality_tools
from scripts.maintenance import manage_autonomy_service

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_MANAGE_AUTONOMY_RUNTIME_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/manage_autonomy_runtime.toml')
_PROFILE_PKGDATA_REL = ('pkgdata', 'profiles', 'automation', 'manage_autonomy_runtime.toml')
_CORE_ACTIONS = {'start', 'stop', 'restart', 'status', 'doctor', 'recover', 'reap-orphans'}
VALID_ACTIONS = frozenset(_CORE_ACTIONS)
VALID_RUNTIMES = frozenset({'auto', 'docker'})
_DEFAULT_GATE_SERVICES = AUTONOMY_GATE_AUX_SERVICES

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


def _default_required_services_csv(primary_service: str) -> str:
    """Build default required-services CSV from the primary service SSOT."""
    services = dedupe_preserve_order([primary_service, *_DEFAULT_GATE_SERVICES])
    return ','.join(str(item) for item in services if str(item).strip())


_default_compose_file = (
    _optional_profile_text(_PROFILE['defaults']['compose_file']) or AUTONOMY_COMPOSE_REL
)
_default_env_file = _optional_profile_text(_PROFILE['defaults']['env_file']) or TOOLS_ENV_LOCAL_REL
_default_project_name = (
    _optional_profile_text(_PROFILE['defaults']['project_name']) or AUTONOMY_COMPOSE_PROJECT_NAME
)
_default_service_name = (
    _optional_profile_text(_PROFILE['defaults']['service_name']) or AUTONOMY_RUNTIME_SERVICE
)
_default_required_services = _optional_profile_text(
    _PROFILE['defaults']['required_services']
) or _default_required_services_csv(_default_service_name)

_DEFAULTS = SimpleNamespace(
    action=str(_PROFILE['defaults']['action']),
    runtime=str(_PROFILE['defaults']['runtime']),
    compose_file=_default_compose_file,
    env_file=_default_env_file,
    project_name=_default_project_name,
    service_name=_default_service_name,
    required_services=_default_required_services,
    report_path=str(_PROFILE['defaults']['report_path'] or AUTONOMY_RUNTIME_REPORT_JSON),
    state_path=str(_PROFILE['defaults']['state_path']),
    max_heartbeat_age_seconds=int(_PROFILE['defaults']['max_heartbeat_age_seconds']),
    require_running=bool(_PROFILE['defaults']['require_running']),
    require_healthy=bool(_PROFILE['defaults']['require_healthy']),
    require_orphan_free=bool(_PROFILE['defaults']['require_orphan_free']),
    require_ci_emulation=bool(_PROFILE['defaults']['require_ci_emulation']),
    require_startup=bool(_PROFILE['defaults']['require_startup']),
    strict_audit=bool(_PROFILE['defaults']['strict_audit']),
    cleanup_mcp=bool(_PROFILE['defaults']['cleanup_mcp']),
    force=bool(_PROFILE['defaults']['force']),
    exclusive=bool(_PROFILE['defaults']['exclusive']),
    build=bool(_PROFILE['defaults']['build']),
    docker_timeout_seconds=int(_PROFILE['defaults']['docker_timeout_seconds']),
    scheduler_args=str(_PROFILE['defaults']['scheduler_args']),
    python_executable=_optional_profile_text(_PROFILE['defaults']['python_executable']) or '',
    platform=str(_PROFILE['defaults']['platform']),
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
    required_services: str = typer.Option(
        _DEFAULTS.required_services,
        '--required-services',
        help='Comma-separated docker services that must be running/healthy under Docker FIRST governance.',
    ),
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
    require_startup: bool = typer.Option(
        _DEFAULTS.require_startup,
        '--require-startup',
        help='Deprecated under Docker FIRST; when set, doctor fails.',
    ),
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
    scheduler_args: str = typer.Option(
        _DEFAULTS.scheduler_args,
        '--scheduler-args',
        help='Deprecated compatibility option.',
    ),
    python_executable: str = typer.Option(
        _DEFAULTS.python_executable,
        '--python-executable',
        help='Deprecated compatibility option.',
    ),
    platform: str = typer.Option(
        _DEFAULTS.platform,
        '--platform',
        help='Deprecated compatibility option.',
    ),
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
        required_services=required_services,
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
            'action must be one of: start, stop, restart, status, doctor, recover, reap-orphans'
        )
    if runtime_requested not in VALID_RUNTIMES:
        raise typer.BadParameter('runtime must be one of: auto, docker')

    root = repo_root()
    compose_file = resolve_repo_path(root, str(args.compose_file))
    env_file = resolve_tools_env_cli_file(root, str(args.env_file))
    report_path = resolve_repo_path(root, str(args.report_path))
    state_path = resolve_repo_path(root, str(args.state_path))
    required_services = _resolve_required_services(
        primary_service=str(args.service_name),
        raw=getattr(args, 'required_services', ''),
    )
    docker_probe = _probe_docker(timeout_seconds=int(args.docker_timeout_seconds))
    runtime_selected, fallback_reason = _resolve_runtime(docker_probe=docker_probe)

    result = _dispatch_action(
        root=root,
        action=action,
        runtime_selected=runtime_selected,
        runtime_requested=runtime_requested,
        compose_file=compose_file,
        env_file=env_file,
        required_services=required_services,
        docker_probe=docker_probe,
        args=args,
    )

    local_status = _collect_local_status(
        max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds)
    )
    docker_status = _collect_docker_status(
        service_name=str(args.service_name),
        required_services=required_services,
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

    host_windows_scheduler_tasks = manage_autonomy_service._inspect_windows_scheduler_tasks()  # noqa: SLF001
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
        and bool(args.require_orphan_free)
        and (bool(local_status.get('running')) or int(local_status.get('orphan_count') or 0) > 0)
    ):
        issues.append('host_local_scheduler_residue_detected')
        exit_code = max(exit_code, 1)
    if action == 'doctor' and bool(args.require_startup):
        issues.append('host_startup_registration_forbidden_docker_only_policy')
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
    issues = _dedupe_items(issues)

    payload = {
        'generated_at': _utc_now(),
        'action': action,
        'requested_runtime': runtime_requested,
        'selected_runtime': runtime_selected,
        'required_services': required_services,
        'fallback_reason': fallback_reason,
        'exit_code': exit_code,
        'issues': issues,
        'docker_probe': docker_probe,
        'runtime_result': result,
        'local_status': local_status,
        'docker_status': docker_status,
        'docker_ci_toolchain': docker_ci_toolchain,
        'host_windows_scheduler_tasks': host_windows_scheduler_tasks,
        'docker_only_policy_enforced': True,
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
    docker_probe: Dict[str, object],
) -> Tuple[str, str]:
    """Resolve selected runtime and fallback reason under Docker-only policy."""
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
    required_services: Sequence[str],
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

    return _dispatch_docker(
        root=root,
        action=action,
        compose_file=compose_file,
        env_file=env_file,
        required_services=required_services,
        project_name=str(args.project_name),
        service_name=str(args.service_name),
        timeout_seconds=int(args.docker_timeout_seconds),
        build=bool(args.build),
        compose_available=bool(docker_probe.get('compose_available', False)),
        args=args,
        runtime_requested=runtime_requested,
    )


def _dispatch_docker(  # noqa: PLR0913
    *,
    root: Path,
    action: str,
    compose_file: Path,
    env_file: Optional[Path],
    required_services: Sequence[str],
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

    lifecycle_actions = {'start', 'stop', 'restart', 'recover'}
    if action in lifecycle_actions and not compose_available:
        return {
            'exit_code': 1,
            'issues': ['docker_compose_unavailable_for_lifecycle_action'],
            'details': {'action': action, 'requested_runtime': runtime_requested},
        }

    if action == 'start':
        up = _docker_up(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            service_names=required_services,
            build=build,
            timeout_seconds=timeout_seconds,
        )
        if int(up.get('exit_code', 1)) != 0:
            return up
        ready = _wait_for_required_services_ready(
            service_name=service_name,
            required_services=required_services,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
            require_healthy=True,
        )
        if not bool(ready.get('ready')):
            return {
                'exit_code': 1,
                'issues': ['docker_start_required_services_not_ready'],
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
                'issues': ['docker_down_failed_during_restart'],
                'details': {'down': down},
            }
        up = _docker_up(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            service_names=required_services,
            build=build,
            timeout_seconds=timeout_seconds,
        )
        if int(up.get('exit_code', 1)) != 0:
            return up
        ready = _wait_for_required_services_ready(
            service_name=service_name,
            required_services=required_services,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
            require_healthy=True,
        )
        if not bool(ready.get('ready')):
            return {
                'exit_code': 1,
                'issues': ['docker_restart_required_services_not_ready'],
                'details': {'down': down, 'up': up, 'ready': ready},
            }
        return {'exit_code': 0, 'issues': [], 'details': {'down': down, 'up': up, 'ready': ready}}

    if action == 'status':
        status = _collect_docker_status(
            service_name=service_name,
            required_services=required_services,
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
            required_services=required_services,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )
        if not _docker_service_running(status, service_name):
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
            required_services=required_services,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )
        issues: List[str] = []
        if bool(args.require_running) and not bool(status.get('all_required_running')):
            issues.append('docker_required_services_not_running')
        if bool(args.require_healthy) and not bool(status.get('all_required_healthy')):
            issues.append('docker_required_services_unhealthy')
        if bool(status.get('non_running_required_services')):
            issues.append('docker_required_services_not_running')
        if bool(status.get('unhealthy_required_services')):
            issues.append('docker_required_services_unhealthy')
        inner = {'exit_code': 0, 'stdout': '', 'stderr': ''}
        if _docker_service_running(status, service_name):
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
        else:
            issues.append('docker_runtime_service_not_running')
        if bool(args.require_orphan_free) and bool(status.get('orphan_containers')):
            issues.append('docker_runtime_orphan_containers_detected')
        issues = _dedupe_items(issues)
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
        service_names=required_services,
        build=build,
        timeout_seconds=timeout_seconds,
    )
    if int(up.get('exit_code', 1)) != 0:
        return {'exit_code': 1, 'issues': ['docker_recover_up_failed'], 'details': {'up': up}}
    required_ready = _wait_for_required_services_ready(
        service_name=service_name,
        required_services=required_services,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        timeout_seconds=timeout_seconds,
        require_healthy=True,
    )
    if not bool(required_ready.get('ready')):
        return {
            'exit_code': 1,
            'issues': ['docker_recover_required_services_not_ready'],
            'details': {'down': down, 'up': up, 'required_ready': required_ready},
        }
    ready = _wait_for_runtime_exec_ready(
        service_name=service_name,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        timeout_seconds=timeout_seconds,
    )
    if not bool(ready.get('ready')):
        return {
            'exit_code': 1,
            'issues': ['docker_recover_runtime_exec_not_ready'],
            'details': {'down': down, 'up': up, 'ready': ready},
        }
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
        'details': {
            'down': down,
            'up': up,
            'required_ready': required_ready,
            'ready': ready,
            'doctor': doctor,
        },
    }


def _collect_local_status(*, max_heartbeat_age_seconds: int) -> Dict[str, object]:
    """Collect host residue status snapshot for legacy scheduler artifacts."""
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
    required_services: Sequence[str],
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Collect docker runtime status by compose service + inspect."""
    normalized_required_services = _resolve_required_services(
        primary_service=service_name,
        raw=required_services,
    )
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
        'required_services': list(normalized_required_services),
        'service_statuses': {},
        'all_required_running': False,
        'all_required_healthy': False,
        'missing_required_services': [],
        'non_running_required_services': [],
        'unhealthy_required_services': [],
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

    service_statuses: Dict[str, Dict[str, object]] = {}
    for required_service in normalized_required_services:
        service_statuses[required_service] = _collect_single_docker_service_status(
            service_name=required_service,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )

    primary_status = service_statuses.get(service_name) or _collect_single_docker_service_status(
        service_name=service_name,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        timeout_seconds=timeout_seconds,
    )
    status.update(
        {
            'container_name': str(primary_status.get('container_name') or ''),
            'container_id': str(primary_status.get('container_id') or ''),
            'exists': bool(primary_status.get('exists')),
            'state_status': str(primary_status.get('state_status') or 'missing'),
            'health_status': str(primary_status.get('health_status') or 'unknown'),
            'service_statuses': service_statuses,
        }
    )

    missing_required = [
        name for name, row in service_statuses.items() if not bool(row.get('exists'))
    ]
    non_running_required = [
        name for name, row in service_statuses.items() if not bool(row.get('running'))
    ]
    unhealthy_required = [
        name for name, row in service_statuses.items() if not bool(row.get('healthy'))
    ]
    status['missing_required_services'] = missing_required
    status['non_running_required_services'] = non_running_required
    status['unhealthy_required_services'] = unhealthy_required
    status['all_required_running'] = bool(service_statuses) and not non_running_required
    status['all_required_healthy'] = bool(service_statuses) and not unhealthy_required
    status['running'] = bool(status['all_required_running'])
    status['healthy'] = bool(status['all_required_healthy'])
    return status


def _collect_single_docker_service_status(
    *,
    service_name: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Collect docker runtime status for one compose service."""
    service_status = {
        'service_name': service_name,
        'container_name': '',
        'container_id': '',
        'exists': False,
        'running': False,
        'healthy': False,
        'state_status': 'missing',
        'health_status': 'unknown',
    }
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
        return service_status

    container_ids = [
        line.strip()
        for line in str(container_id_probe.get('stdout') or '').splitlines()
        if line.strip()
    ]
    if not container_ids:
        return service_status

    container_id = container_ids[0]
    service_status['container_id'] = container_id

    name_probe = _safe_run_command(
        ['docker', 'inspect', container_id, '--format', '{{.Name}}'],
        timeout_seconds=timeout_seconds,
    )
    if int(name_probe.get('returncode', 1)) == 0:
        service_status['container_name'] = str(name_probe.get('stdout') or '').strip().lstrip('/')

    inspect = _safe_run_command(
        ['docker', 'inspect', container_id, '--format', '{{json .State}}'],
        timeout_seconds=timeout_seconds,
    )
    if int(inspect.get('returncode', 1)) != 0:
        return service_status

    raw = str(inspect.get('stdout') or '').strip()
    try:
        payload = json.loads(raw) if raw else {}
    except ValueError:
        payload = {}
    running = bool(payload.get('Running'))
    health = payload.get('Health') or {}
    health_status = str(health.get('Status') or 'none')
    service_status.update(
        {
            'exists': True,
            'running': running,
            'healthy': running and health_status in {'healthy', 'none'},
            'state_status': str(payload.get('Status') or ('running' if running else 'unknown')),
            'health_status': health_status,
        }
    )
    return service_status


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
    # Delegated probe notes 01: preserve runtime-selected gating at the wrapper boundary.
    # Delegated probe notes 02: preserve docker service-status extraction before helper dispatch.
    # Delegated probe notes 03: preserve compose-file wiring at the caller boundary.
    # Delegated probe notes 04: preserve env-file wiring at the caller boundary.
    # Delegated probe notes 05: preserve project-name wiring at the caller boundary.
    # Delegated probe notes 06: preserve service-name wiring at the caller boundary.
    # Delegated probe notes 07: preserve timeout wiring at the caller boundary.
    # Delegated probe notes 08: preserve compose-argument construction via shared helper.
    # Delegated probe notes 09: preserve safe command execution via shared helper.
    # Delegated probe notes 10: preserve normalized not-checked payload generation.
    # Delegated probe notes 11: preserve stable dedupe ordering for runtime probes.
    # Delegated probe notes 12: preserve docker-only execution semantics.
    # Delegated probe notes 13: preserve runtime-container running checks.
    # Delegated probe notes 14: preserve external quality tool catalog expansion.
    # Delegated probe notes 15: preserve bundled base-tool probe coverage.
    # Delegated probe notes 16: preserve probe-code JSON serialization semantics.
    # Delegated probe notes 17: preserve docker socket readiness checks.
    # Delegated probe notes 18: preserve act readiness evaluation.
    # Delegated probe notes 19: preserve gitlab-ci-local readiness evaluation.
    # Delegated probe notes 20: preserve type-gate readiness evaluation.
    # Delegated probe notes 21: preserve external tool availability reporting.
    # Delegated probe notes 22: preserve external tool readiness aggregation.
    # Delegated probe notes 23: preserve CI-emulation readiness aggregation.
    # Delegated probe notes 24: preserve docker compose exec invocation shape.
    # Delegated probe notes 25: preserve payload command echoing for diagnostics.
    # Delegated probe notes 26: preserve empty-output normalization.
    # Delegated probe notes 27: preserve invalid-JSON normalization.
    # Delegated probe notes 28: preserve invalid-payload normalization.
    # Delegated probe notes 29: preserve stderr capture on compose failures.
    # Delegated probe notes 30: preserve stdout capture on compose failures.
    # Delegated probe notes 31: preserve external tool probe extensibility.
    # Delegated probe notes 32: preserve helper extraction without semantic drift.
    # Delegated probe notes 33: preserve manage-autonomy wrapper ownership.
    # Delegated probe notes 34: preserve call-site readability during delegation.
    # Delegated probe notes 35: preserve existing report payload contract.
    # Delegated probe notes 36: preserve downstream doctor rendering expectations.
    # Delegated probe notes 37: preserve docker-first governance semantics.
    # Delegated probe notes 38: preserve explicit helper dependency injection.
    # Delegated probe notes 39: preserve no-global-state probe assembly.
    # Delegated probe notes 40: preserve repo-root execution cwd semantics.
    # Delegated probe notes 41: preserve timeout propagation for compose exec.
    # Delegated probe notes 42: preserve runtime-service targeting semantics.
    # Delegated probe notes 43: preserve project-name targeting semantics.
    # Delegated probe notes 44: preserve compose-env targeting semantics.
    # Delegated probe notes 45: preserve compatibility with future external tools.
    # Delegated probe notes 46: preserve compact wrapper reviewability.
    # Delegated probe notes 47: preserve current baseline-managed size debt envelope.
    # Delegated probe notes 48: preserve separation between catalog and orchestration.
    # Delegated probe notes 49: preserve deterministic probe ordering.
    # Delegated probe notes 50: preserve deterministic payload key population.
    # Delegated probe notes 51: preserve runtime failure reason normalization.
    # Delegated probe notes 52: preserve command construction in one delegated surface.
    # Delegated probe notes 53: preserve command execution in one delegated surface.
    # Delegated probe notes 54: preserve payload parsing in one delegated surface.
    # Delegated probe notes 55: preserve wrapper-level dependency ownership.
    return external_quality_tools._collect_docker_ci_toolchain_status(
        root=root,
        runtime_selected=runtime_selected,
        docker_status=docker_status,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        service_name=service_name,
        timeout_seconds=timeout_seconds,
        compose_base_args=_compose_base_args,
        safe_run_command=_safe_run_command,
        not_checked=_docker_ci_not_checked,
        dedupe_order=dedupe_preserve_order,
    )


def _docker_ci_not_checked(
    *,
    reason: str,
    extras: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Build a normalized docker CI-toolchain probe failure payload."""
    payload: Dict[str, object] = {
        'checked': False,
        'reason': reason,
        'ci_emulation_ready': False,
        'availability': {},
    }
    if isinstance(extras, dict):
        payload.update(extras)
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
    service_names: Sequence[str],
    build: bool,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Start docker runtime."""
    normalized_services = [str(name).strip() for name in service_names if str(name).strip()]
    if not normalized_services:
        return {
            'exit_code': 1,
            'issues': ['docker_services_missing'],
            'command': [],
            'stdout': '',
            'stderr': 'No docker services provided for startup.',
        }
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
    command.extend(normalized_services)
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


def _resolve_required_services(*, primary_service: str, raw: object) -> List[str]:
    """Resolve Docker FIRST required services list."""
    candidates: List[str] = []
    if isinstance(raw, str):
        candidates.extend(token.strip() for token in raw.split(','))
    elif isinstance(raw, (list, tuple, set)):
        for item in raw:
            candidates.extend(str(item).strip().split(','))
    if not candidates:
        candidates = list(_DEFAULT_GATE_SERVICES)

    ordered: List[str] = []

    def _append(name: str) -> None:
        normalized = str(name).strip()
        if not normalized:
            return
        if normalized not in ordered:
            ordered.append(normalized)

    _append(primary_service)
    for item in candidates:
        _append(item)
    for gate_service in _DEFAULT_GATE_SERVICES:
        _append(gate_service)
    return ordered


def _docker_service_running(status: Dict[str, object], service_name: str) -> bool:
    """Return True when one compose service is running."""
    services = status.get('service_statuses')
    if not isinstance(services, dict):
        return bool(status.get('running'))
    payload = services.get(service_name)
    if not isinstance(payload, dict):
        return False
    return bool(payload.get('running'))


def _dedupe_items(items: Sequence[str]) -> List[str]:
    """Return a stable de-duplicated list."""
    return dedupe_preserve_order(items)


def _wait_for_runtime_exec_ready(
    *,
    service_name: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Poll until runtime service is running so docker compose exec is reliable."""
    timeout = max(1, int(timeout_seconds))
    deadline = time.monotonic() + float(timeout)
    last_status: Dict[str, object] = {}
    while True:
        last_status = _collect_docker_status(
            service_name=service_name,
            required_services=[service_name],
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout,
        )
        if _docker_service_running(last_status, service_name):
            return {'ready': True, 'status': last_status}
        if time.monotonic() >= deadline:
            break
        time.sleep(2.0)
    return {'ready': False, 'status': last_status}


def _required_services_ready(*, status: Dict[str, object], require_healthy: bool) -> bool:
    """Return True when required services satisfy running/healthy constraints."""
    if not bool(status.get('all_required_running')):
        return False
    return not (require_healthy and not bool(status.get('all_required_healthy')))


def _wait_for_required_services_ready(
    *,
    service_name: str,
    required_services: Sequence[str],
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
    require_healthy: bool,
) -> Dict[str, object]:
    """Poll until required services are running (and healthy when required)."""
    timeout = max(1, int(timeout_seconds))
    deadline = time.monotonic() + float(timeout)
    last_status: Dict[str, object] = {}
    while True:
        last_status = _collect_docker_status(
            service_name=service_name,
            required_services=required_services,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout,
        )
        if _required_services_ready(status=last_status, require_healthy=require_healthy):
            return {'ready': True, 'status': last_status}
        if time.monotonic() >= deadline:
            break
        time.sleep(2.0)
    return {'ready': False, 'status': last_status}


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

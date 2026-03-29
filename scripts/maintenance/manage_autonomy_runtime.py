"""Unified autonomy runtime manager with Docker-only execution semantics."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.autonomy_runtime_docker as docker_runtime
import di_effect_tooling.repo.autonomy_runtime_docker_services as docker_runtime_services
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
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
    required_services = docker_runtime_services.resolve_required_services(
        primary_service=str(args.service_name),
        raw=getattr(args, 'required_services', ''),
    )
    docker_probe = docker_runtime.probe_docker_runtime(
        timeout_seconds=int(args.docker_timeout_seconds)
    )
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
    docker_status = docker_runtime_services.collect_docker_runtime_status(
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
    docker_ci_toolchain = docker_runtime.collect_docker_ci_toolchain_status_payload(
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
    issues = dedupe_preserve_order(issues)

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

    return docker_runtime.dispatch_docker_runtime_action(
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


def _collect_local_status(*, max_heartbeat_age_seconds: int) -> Dict[str, object]:
    """Collect host residue status snapshot for legacy scheduler artifacts."""
    try:
        return manage_autonomy_service._scheduler_status(  # noqa: SLF001
            max_heartbeat_age_seconds=max_heartbeat_age_seconds
        )
    except Exception as exc:  # pragma: no cover - defensive
        return {'running': False, 'healthy': False, 'status_error': str(exc)}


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

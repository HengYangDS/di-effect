"""Unified autonomy service control-plane for lifecycle/startup/doctor actions."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from csv import reader as csv_reader
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from scripts.maintenance import audit_process_lifecycle
from scripts.maintenance import install_local_scheduler_startup
from scripts.maintenance import manage_local_scheduler
from scripts.maintenance.autonomy_service_registry import list_services
from scripts.ops import cleanup_mcp_memory_processes

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
VALID_ACTIONS = {
    'start',
    'stop',
    'restart',
    'status',
    'reap-orphans',
    'enable-startup',
    'disable-startup',
    'startup-status',
    'doctor',
    'recover',
}
_DEFAULTS = SimpleNamespace(
    action='status',
    scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
    python_executable='',
    platform='auto',
    report_path='var/artifacts/autonomy/autonomy_service_report.json',
    max_heartbeat_age_seconds=300,
    require_running=False,
    require_healthy=False,
    require_orphan_free=True,
    require_startup=False,
    strict_audit=False,
    cleanup_mcp=False,
    force=True,
)
LEGACY_WINDOWS_TASK_PREFIX = 'di-effect-autonomous-'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage autonomy service control-plane.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    action: str = typer.Argument(
        _DEFAULTS.action,
        help='Action: start|stop|restart|status|reap-orphans|enable-startup|disable-startup|startup-status|doctor|recover.',
    ),
    scheduler_args: str = typer.Option(
        _DEFAULTS.scheduler_args,
        '--scheduler-args',
        help='Arguments forwarded to local scheduler when starting/restarting/recovering.',
    ),
    python_executable: str = typer.Option(
        _DEFAULTS.python_executable,
        '--python-executable',
        help='Python executable for scheduler startup (defaults to manager default).',
    ),
    platform: str = typer.Option(
        _DEFAULTS.platform,
        '--platform',
        help='Startup platform target: auto|windows|linux|macos.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Unified control-plane report JSON path.',
    ),
    max_heartbeat_age_seconds: int = typer.Option(
        _DEFAULTS.max_heartbeat_age_seconds,
        '--max-heartbeat-age-seconds',
        min=1,
        help='Heartbeat staleness threshold used by status/doctor.',
    ),
    require_running: bool = typer.Option(
        _DEFAULTS.require_running,
        '--require-running',
        help='Status/doctor fails when scheduler is not running.',
    ),
    require_healthy: bool = typer.Option(
        _DEFAULTS.require_healthy,
        '--require-healthy',
        help='Status/doctor fails when scheduler heartbeat is stale.',
    ),
    require_orphan_free: bool = typer.Option(
        _DEFAULTS.require_orphan_free,
        '--require-orphan-free/--allow-orphans',
        help='Doctor fails when orphan scheduler processes are detected.',
    ),
    require_startup: bool = typer.Option(
        _DEFAULTS.require_startup,
        '--require-startup',
        help='Doctor fails when startup registration check fails.',
    ),
    strict_audit: bool = typer.Option(
        _DEFAULTS.strict_audit,
        '--strict-audit',
        help='Doctor fails on unmanaged high-severity lifecycle findings.',
    ),
    cleanup_mcp: bool = typer.Option(
        _DEFAULTS.cleanup_mcp,
        '--cleanup-mcp',
        help='Doctor/recover will terminate detected MCP memory processes.',
    ),
    force: bool = typer.Option(
        _DEFAULTS.force,
        '--force/--no-force',
        help='Force-kill scheduler when graceful stop times out.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run unified autonomy service action."""
    args = SimpleNamespace(
        action=action,
        scheduler_args=scheduler_args,
        python_executable=python_executable,
        platform=platform,
        report_path=report_path,
        max_heartbeat_age_seconds=max_heartbeat_age_seconds,
        require_running=require_running,
        require_healthy=require_healthy,
        require_orphan_free=require_orphan_free,
        require_startup=require_startup,
        strict_audit=strict_audit,
        cleanup_mcp=cleanup_mcp,
        force=force,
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
    """Dispatch control-plane action."""
    action = str(args.action).strip().lower()
    if action not in VALID_ACTIONS:
        message = 'Unsupported action: {0}'.format(action)
        raise typer.BadParameter(message)
    root = repo_root()
    report_path = _resolve_path(root, str(args.report_path))

    if action in {'start', 'stop', 'restart', 'status', 'reap-orphans'}:
        code = _run_scheduler_action(
            action=action,
            scheduler_args=str(args.scheduler_args),
            python_executable=str(args.python_executable),
            max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds),
            require_running=bool(args.require_running),
            require_healthy=bool(args.require_healthy),
            force=bool(args.force),
        )
        status = _scheduler_status(max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds))
        legacy_windows_scheduler = _inspect_legacy_windows_scheduler_tasks()
        _write_report(
            report_path,
            {
                'generated_at': _utc_now(),
                'action': action,
                'exit_code': code,
                'status': status,
                'legacy_windows_scheduler_tasks': legacy_windows_scheduler,
                'services': list_services(),
            },
        )
        return code

    if action in {'enable-startup', 'disable-startup', 'startup-status'}:
        mode = {'enable-startup': 'apply', 'disable-startup': 'remove', 'startup-status': 'check'}[
            action
        ]
        code = _run_startup_action(
            mode=mode,
            platform=str(args.platform),
            scheduler_args=str(args.scheduler_args),
            python_executable=str(args.python_executable),
        )
        _write_report(
            report_path,
            {
                'generated_at': _utc_now(),
                'action': action,
                'mode': mode,
                'exit_code': code,
                'services': list_services(),
            },
        )
        return code

    if action == 'doctor':
        doctor = _run_doctor(
            platform=str(args.platform),
            scheduler_args=str(args.scheduler_args),
            python_executable=str(args.python_executable),
            max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds),
            require_running=bool(args.require_running),
            require_healthy=bool(args.require_healthy),
            require_orphan_free=bool(args.require_orphan_free),
            require_startup=bool(args.require_startup),
            strict_audit=bool(args.strict_audit),
            cleanup_mcp=bool(args.cleanup_mcp),
        )
        _write_report(
            report_path,
            {
                'generated_at': _utc_now(),
                'action': action,
                'services': list_services(),
                **doctor,
            },
        )
        return int(doctor.get('exit_code', 1))

    recover = _run_recover(
        platform=str(args.platform),
        scheduler_args=str(args.scheduler_args),
        python_executable=str(args.python_executable),
        max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds),
        require_running=bool(args.require_running),
        require_healthy=bool(args.require_healthy),
        require_orphan_free=bool(args.require_orphan_free),
        require_startup=bool(args.require_startup),
        cleanup_mcp=bool(args.cleanup_mcp),
        force=bool(args.force),
    )
    _write_report(
        report_path,
        {
            'generated_at': _utc_now(),
            'action': action,
            'services': list_services(),
            **recover,
        },
    )
    return int(recover.get('exit_code', 1))


def _run_scheduler_action(  # noqa: PLR0913
    *,
    action: str,
    scheduler_args: str,
    python_executable: str,
    max_heartbeat_age_seconds: int,
    require_running: bool,
    require_healthy: bool,
    force: bool,
) -> int:
    """Run a scheduler lifecycle action through the canonical manager."""
    defaults = dict(vars(manage_local_scheduler._DEFAULTS))
    args = SimpleNamespace(**defaults)
    args.action = action
    args.scheduler_args = scheduler_args or str(args.scheduler_args)
    if str(python_executable).strip():
        args.python_executable = str(python_executable).strip()
    args.max_heartbeat_age_seconds = int(max_heartbeat_age_seconds)
    args.require_running = bool(require_running)
    args.require_healthy = bool(require_healthy)
    args.force = bool(force)
    return int(manage_local_scheduler._run(args))  # noqa: SLF001


def _scheduler_status(*, max_heartbeat_age_seconds: int) -> Dict[str, object]:
    """Collect scheduler status snapshot."""
    root = repo_root()
    defaults = manage_local_scheduler._DEFAULTS
    return manage_local_scheduler._collect_status(  # noqa: SLF001
        lock_path=manage_local_scheduler._resolve_path(root, str(defaults.lock_path)),  # noqa: SLF001
        stop_signal_path=manage_local_scheduler._resolve_path(root, str(defaults.stop_signal_path)),  # noqa: SLF001
        heartbeat_path=manage_local_scheduler._resolve_path(root, str(defaults.heartbeat_path)),  # noqa: SLF001
        state_path=manage_local_scheduler._resolve_path(root, str(defaults.state_path)),  # noqa: SLF001
        scheduler_module=str(defaults.scheduler_module),
        max_heartbeat_age_seconds=int(max_heartbeat_age_seconds),
    )


def _run_startup_action(
    *,
    mode: str,
    platform: str,
    scheduler_args: str,
    python_executable: str,
) -> int:
    """Run startup installer action."""
    defaults = dict(vars(install_local_scheduler_startup._DEFAULTS))
    args = SimpleNamespace(**defaults)
    args.apply = mode == 'apply'
    args.check = mode == 'check'
    args.remove = mode == 'remove'
    args.platform = platform
    args.scheduler_args = scheduler_args or str(args.scheduler_args)
    if str(python_executable).strip():
        args.python_executable = str(python_executable).strip()
    return int(install_local_scheduler_startup._run(args))  # noqa: SLF001


def _run_doctor(  # noqa: PLR0913
    *,
    platform: str,
    scheduler_args: str,
    python_executable: str,
    max_heartbeat_age_seconds: int,
    require_running: bool,
    require_healthy: bool,
    require_orphan_free: bool,
    require_startup: bool,
    strict_audit: bool,
    cleanup_mcp: bool,
) -> Dict[str, object]:
    """Run consolidated doctor checks for autonomy service."""
    scheduler_status = _scheduler_status(max_heartbeat_age_seconds=max_heartbeat_age_seconds)
    startup_code = _run_startup_action(
        mode='check',
        platform=platform,
        scheduler_args=scheduler_args,
        python_executable=python_executable,
    )
    audit_defaults = dict(vars(audit_process_lifecycle._DEFAULTS))
    audit_args = SimpleNamespace(**audit_defaults)
    audit_args.strict = bool(strict_audit)
    audit_code = int(audit_process_lifecycle._run(audit_args))  # noqa: SLF001
    audit_snapshot = _read_audit_snapshot(audit_args)

    cleanup = _mcp_cleanup(clean=cleanup_mcp)
    legacy_windows_scheduler = _inspect_legacy_windows_scheduler_tasks()
    issues = []
    if bool(require_running) and not bool(scheduler_status.get('running')):
        issues.append('scheduler_not_running')
    if bool(require_healthy) and not bool(scheduler_status.get('healthy')):
        issues.append('scheduler_unhealthy')
    if bool(require_orphan_free) and int(scheduler_status.get('orphan_count', 0)) > 0:
        issues.append('scheduler_orphan_processes_detected')
    if bool(require_startup) and startup_code != 0:
        issues.append('startup_check_failed')
    if audit_code != 0:
        issues.append('process_lifecycle_audit_failed')
    if int(cleanup.get('exit_code', 0)) != 0:
        issues.append('mcp_cleanup_failed')
    if bool(legacy_windows_scheduler.get('supported', False)):
        if int(legacy_windows_scheduler.get('query_exit_code', 0)) != 0:
            issues.append('legacy_windows_scheduler_task_query_failed')
        elif bool(legacy_windows_scheduler.get('detected')):
            issues.append('legacy_windows_scheduler_tasks_detected')
    exit_code = 0 if not issues else 1
    emit_line(
        'Autonomy doctor: scheduler_running={0} healthy={1} orphans={2} startup_ok={3} audit_ok={4} mcp_targets={5}'.format(
            scheduler_status.get('running'),
            scheduler_status.get('healthy'),
            scheduler_status.get('orphan_count', 0),
            startup_code == 0,
            audit_code == 0,
            cleanup.get('targets', 0),
        )
    )
    return {
        'exit_code': exit_code,
        'issues': issues,
        'services': list_services(),
        'scheduler_status': scheduler_status,
        'startup_check_exit_code': startup_code,
        'audit_exit_code': audit_code,
        'audit_snapshot': audit_snapshot,
        'mcp_cleanup': cleanup,
        'legacy_windows_scheduler_tasks': legacy_windows_scheduler,
    }


def _run_recover(  # noqa: PLR0913
    *,
    platform: str,
    scheduler_args: str,
    python_executable: str,
    max_heartbeat_age_seconds: int,
    require_running: bool,
    require_healthy: bool,
    require_orphan_free: bool,
    require_startup: bool,
    cleanup_mcp: bool,
    force: bool,
) -> Dict[str, object]:
    """Run recover sequence: stop -> optional cleanup -> start -> doctor."""
    steps: Dict[str, object] = {}
    stop_code = _run_scheduler_action(
        action='stop',
        scheduler_args=scheduler_args,
        python_executable=python_executable,
        max_heartbeat_age_seconds=max_heartbeat_age_seconds,
        require_running=False,
        require_healthy=False,
        force=force,
    )
    steps['stop_exit_code'] = stop_code
    if stop_code != 0:
        return {'exit_code': 1, 'steps': steps, 'issues': ['stop_failed']}

    steps['mcp_cleanup'] = _mcp_cleanup(clean=cleanup_mcp)
    if int(steps['mcp_cleanup'].get('exit_code', 0)) != 0:
        return {'exit_code': 1, 'steps': steps, 'issues': ['mcp_cleanup_failed']}

    steps['legacy_windows_scheduler_cleanup'] = _disable_legacy_windows_scheduler_tasks()
    if int(steps['legacy_windows_scheduler_cleanup'].get('exit_code', 0)) != 0:
        return {
            'exit_code': 1,
            'steps': steps,
            'issues': ['legacy_windows_scheduler_task_disable_failed'],
        }

    start_code = _run_scheduler_action(
        action='start',
        scheduler_args=scheduler_args,
        python_executable=python_executable,
        max_heartbeat_age_seconds=max_heartbeat_age_seconds,
        require_running=False,
        require_healthy=False,
        force=force,
    )
    steps['start_exit_code'] = start_code
    if start_code != 0:
        return {'exit_code': 1, 'steps': steps, 'issues': ['start_failed']}

    doctor = _run_doctor(
        platform=platform,
        scheduler_args=scheduler_args,
        python_executable=python_executable,
        max_heartbeat_age_seconds=max_heartbeat_age_seconds,
        require_running=require_running,
        require_healthy=require_healthy,
        require_orphan_free=require_orphan_free,
        require_startup=require_startup,
        strict_audit=False,
        cleanup_mcp=False,
    )
    steps['doctor'] = doctor
    return {
        'exit_code': int(doctor.get('exit_code', 1)),
        'steps': steps,
        'issues': list(doctor.get('issues') or []),
    }


def _mcp_cleanup(*, clean: bool) -> Dict[str, object]:
    """List or terminate memory-MCP processes."""
    targets = cleanup_mcp_memory_processes._collect_target_pids(  # noqa: SLF001
        cleanup_mcp_memory_processes._list_processes(),  # noqa: SLF001
        os.getpid(),
    )
    if not clean:
        return {'exit_code': 0, 'cleaned': False, 'targets': len(targets), 'pids': targets}
    failures = []
    for pid in targets:
        if not cleanup_mcp_memory_processes._kill_pid(pid):  # noqa: SLF001
            failures.append(pid)
    return {
        'exit_code': 0 if not failures else 1,
        'cleaned': True,
        'targets': len(targets),
        'killed': [pid for pid in targets if pid not in failures],
        'failed': failures,
    }


def _inspect_legacy_windows_scheduler_tasks() -> Dict[str, object]:
    """Inspect legacy Windows scheduled tasks outside local scheduler control-plane."""
    snapshot: Dict[str, object] = {
        'supported': os.name == 'nt',
        'prefix': LEGACY_WINDOWS_TASK_PREFIX,
        'query_exit_code': 0,
        'query_error': '',
        'detected': [],
    }
    if os.name != 'nt':
        snapshot['query_error'] = 'not_windows'
        return snapshot
    result = run_command(
        ['schtasks', '/Query', '/FO', 'CSV', '/NH'],
        cwd=repo_root(),
        check=False,
        capture_output=True,
    )
    snapshot['query_exit_code'] = int(result.returncode)
    if int(result.returncode) != 0:
        snapshot['query_error'] = str(result.stderr or result.stdout or '').strip()
        return snapshot

    prefix = str(LEGACY_WINDOWS_TASK_PREFIX).lower()
    detected = []
    for row in csv_reader((result.stdout or '').splitlines()):
        if not row:
            continue
        task_name = str(row[0]).strip().strip('"')
        if not task_name:
            continue
        normalized = task_name.lstrip('\\')
        base_name = normalized.split('\\')[-1]
        if base_name.lower().startswith(prefix):
            detected.append(base_name)
    snapshot['detected'] = sorted(set(detected))
    return snapshot


def _disable_legacy_windows_scheduler_tasks() -> Dict[str, object]:
    """Disable detected legacy Windows scheduler tasks to prevent unmanaged triggers."""
    snapshot = _inspect_legacy_windows_scheduler_tasks()
    if not bool(snapshot.get('supported', False)):
        return {'exit_code': 0, 'records': [], 'detected': [], 'disabled': [], 'failed': []}
    if int(snapshot.get('query_exit_code', 0)) != 0:
        return {
            'exit_code': 1,
            'records': [],
            'detected': list(snapshot.get('detected') or []),
            'disabled': [],
            'failed': ['query_failed'],
            'query_error': str(snapshot.get('query_error') or ''),
        }

    records = []
    disabled = []
    failed = []
    for task_name in list(snapshot.get('detected') or []):
        result = run_command(
            ['schtasks', '/Change', '/TN', task_name, '/DISABLE'],
            cwd=repo_root(),
            check=False,
            capture_output=True,
        )
        code = int(result.returncode)
        stderr = str(result.stderr or '')
        stdout = str(result.stdout or '')
        is_missing = 'cannot find' in (stderr + '\n' + stdout).lower()
        records.append(
            {
                'task': task_name,
                'exit_code': code,
                'stdout': stdout,
                'stderr': stderr,
            }
        )
        if code == 0 or is_missing:
            disabled.append(task_name)
        else:
            failed.append(task_name)
    return {
        'exit_code': 0 if not failed else 1,
        'records': records,
        'detected': list(snapshot.get('detected') or []),
        'disabled': disabled,
        'failed': failed,
    }


def _read_audit_snapshot(args: SimpleNamespace) -> Dict[str, object]:
    """Read condensed process-lifecycle audit snapshot for doctor reports."""
    root = repo_root()
    report_path = _resolve_path(root, str(args.output_json_path))
    if not report_path.exists():
        return {'report_path': str(report_path), 'available': False}
    try:
        payload = json.loads(report_path.read_text(encoding='utf-8', errors='replace'))
    except ValueError:
        return {'report_path': str(report_path), 'available': False, 'error': 'invalid_json'}
    if not isinstance(payload, dict):
        return {'report_path': str(report_path), 'available': False, 'error': 'invalid_payload'}
    findings = payload.get('findings')
    if not isinstance(findings, list):
        findings = []
    unmanaged = []
    for row in findings:
        if not isinstance(row, dict):
            continue
        if bool(row.get('managed')):
            continue
        unmanaged.append(
            {
                'path': str(row.get('path') or ''),
                'line': int(row.get('line') or 0),
                'signal': str(row.get('signal') or ''),
                'severity': str(row.get('severity') or ''),
            }
        )
    return {
        'report_path': str(report_path),
        'available': True,
        'metrics': payload.get('metrics'),
        'unmanaged_findings': unmanaged[:20],
    }


def _resolve_path(root: Path, value: str) -> Path:
    """Resolve absolute or repo-relative path."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _write_report(path: Path, payload: Dict[str, object]) -> None:
    """Write report JSON."""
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

"""Unified autonomy service control-plane for Temporal-first lifecycle actions."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import shutil
import signal
from csv import reader as csv_reader
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.datetime import datetime_fromisoformat
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import resolve_windows_powershell_host
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_HEARTBEAT_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_LOCAL_SCHEDULER_MANAGER_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_LOCAL_SCHEDULER_STARTUP_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_SCHEDULER_RUNS_NDJSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_SCHEDULER_STATE_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_SERVICE_REPORT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.collections import normalize_and_dedupe_strings
from scripts.maintenance import audit_process_lifecycle
from scripts.maintenance import manage_temporal_schedules
from scripts.maintenance.autonomy_service_registry import list_services
from scripts.ops import cleanup_mcp_memory_processes

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
VALID_ACTIONS = frozenset(
    {'start', 'stop', 'restart', 'status', 'reap-orphans', 'doctor', 'recover'}
)
WINDOWS_TASK_SIGNATURES = (
    'di-effect-autonomous-',
    'di-effect-local-scheduler',
)
LEGACY_PROCESS_SIGNATURES = ('local_scheduler',)
LEGACY_RESIDUE_PATHS = (
    'var/tools/autonomy/locks/local_scheduler.lock',
    'var/tools/autonomy/locks/local_scheduler.stop',
    AUTONOMY_HEARTBEAT_JSON,
    AUTONOMY_SCHEDULER_STATE_JSON,
    AUTONOMY_SCHEDULER_RUNS_NDJSON,
    AUTONOMY_LOCAL_SCHEDULER_MANAGER_JSON,
    AUTONOMY_LOCAL_SCHEDULER_STARTUP_JSON,
)
LEGACY_RESIDUE_GLOBS = ('var/tools/autonomy/startup/*local_scheduler*.cmd',)
EXTERNAL_STARTUP_RESIDUE_PATHS = (
    '~/.config/systemd/user/di-effect-local-scheduler.service',
    '~/Library/LaunchAgents/com.di_effect.local_scheduler.plist',
)

_DEFAULTS = SimpleNamespace(
    action='status',
    address=manage_temporal_schedules._DEFAULTS.address,
    namespace=manage_temporal_schedules._DEFAULTS.namespace,
    task_queue=manage_temporal_schedules._DEFAULTS.task_queue,
    workflow_name=manage_temporal_schedules._DEFAULTS.workflow_name,
    schedule_prefix=manage_temporal_schedules._DEFAULTS.schedule_prefix,
    temporal_jobs=manage_temporal_schedules._DEFAULTS.temporal_jobs,
    profile=manage_temporal_schedules._DEFAULTS.profile,
    cycle_stage=manage_temporal_schedules._DEFAULTS.cycle_stage,
    verify_mode=manage_temporal_schedules._DEFAULTS.verify_mode,
    cycle_executor_mode=manage_temporal_schedules._DEFAULTS.cycle_executor_mode,
    cycle_dry_run=manage_temporal_schedules._DEFAULTS.cycle_dry_run,
    interval_minutes=manage_temporal_schedules._DEFAULTS.interval_minutes,
    enable_learning=manage_temporal_schedules._DEFAULTS.enable_learning,
    discovery_minutes=manage_temporal_schedules._DEFAULTS.discovery_minutes,
    learning_minutes=manage_temporal_schedules._DEFAULTS.learning_minutes,
    execution_timeout_seconds=manage_temporal_schedules._DEFAULTS.execution_timeout_seconds,
    start_timeout_seconds=manage_temporal_schedules._DEFAULTS.start_timeout_seconds,
    overlap_policy=manage_temporal_schedules._DEFAULTS.overlap_policy,
    catchup_window_seconds=manage_temporal_schedules._DEFAULTS.catchup_window_seconds,
    temporal_report_path=manage_temporal_schedules._DEFAULTS.report_path,
    report_path=AUTONOMY_SERVICE_REPORT_JSON,
    max_heartbeat_age_seconds=300,
    require_running=False,
    require_healthy=False,
    require_orphan_free=True,
    require_startup=False,
    strict_audit=False,
    cleanup_mcp=False,
    force=True,
    scheduler_args='--profile daily --cycle-stage full --verify-mode fast --cycle-executor-mode scheduled',
    python_executable='',
    platform='auto',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage autonomy service control-plane.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    action: str = typer.Argument(_DEFAULTS.action),
    address: str = typer.Option(_DEFAULTS.address, '--address'),
    namespace: str = typer.Option(_DEFAULTS.namespace, '--namespace'),
    task_queue: str = typer.Option(_DEFAULTS.task_queue, '--task-queue'),
    workflow_name: str = typer.Option(_DEFAULTS.workflow_name, '--workflow-name'),
    schedule_prefix: str = typer.Option(_DEFAULTS.schedule_prefix, '--schedule-prefix'),
    temporal_jobs: str = typer.Option(_DEFAULTS.temporal_jobs, '--temporal-jobs'),
    profile: str = typer.Option(_DEFAULTS.profile, '--profile'),
    cycle_stage: str = typer.Option(_DEFAULTS.cycle_stage, '--cycle-stage'),
    verify_mode: str = typer.Option(_DEFAULTS.verify_mode, '--verify-mode'),
    cycle_executor_mode: str = typer.Option(
        _DEFAULTS.cycle_executor_mode,
        '--cycle-executor-mode',
    ),
    cycle_dry_run: bool = typer.Option(_DEFAULTS.cycle_dry_run, '--cycle-dry-run'),
    interval_minutes: int = typer.Option(_DEFAULTS.interval_minutes, '--interval-minutes', min=1),
    enable_learning: bool = typer.Option(
        _DEFAULTS.enable_learning,
        '--enable-learning/--disable-learning',
    ),
    discovery_minutes: int = typer.Option(
        _DEFAULTS.discovery_minutes,
        '--discovery-minutes',
        min=1,
    ),
    learning_minutes: int = typer.Option(
        _DEFAULTS.learning_minutes,
        '--learning-minutes',
        min=1,
    ),
    execution_timeout_seconds: int = typer.Option(
        _DEFAULTS.execution_timeout_seconds,
        '--execution-timeout-seconds',
        min=30,
    ),
    start_timeout_seconds: int = typer.Option(
        _DEFAULTS.start_timeout_seconds,
        '--start-timeout-seconds',
        min=1,
    ),
    overlap_policy: str = typer.Option(
        _DEFAULTS.overlap_policy,
        '--overlap-policy',
    ),
    catchup_window_seconds: int = typer.Option(
        _DEFAULTS.catchup_window_seconds,
        '--catchup-window-seconds',
        min=0,
    ),
    temporal_report_path: str = typer.Option(
        _DEFAULTS.temporal_report_path, '--temporal-report-path'
    ),
    report_path: str = typer.Option(_DEFAULTS.report_path, '--report-path'),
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
    require_startup: bool = typer.Option(
        _DEFAULTS.require_startup,
        '--require-startup',
        help='Deprecated under Docker FIRST; when set, doctor fails.',
    ),
    strict_audit: bool = typer.Option(_DEFAULTS.strict_audit, '--strict-audit'),
    cleanup_mcp: bool = typer.Option(_DEFAULTS.cleanup_mcp, '--cleanup-mcp'),
    force: bool = typer.Option(_DEFAULTS.force, '--force/--no-force'),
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
    """Run unified autonomy service action."""
    args = SimpleNamespace(
        action=action,
        address=address,
        namespace=namespace,
        task_queue=task_queue,
        workflow_name=workflow_name,
        schedule_prefix=schedule_prefix,
        temporal_jobs=temporal_jobs,
        profile=profile,
        cycle_stage=cycle_stage,
        verify_mode=verify_mode,
        cycle_executor_mode=cycle_executor_mode,
        cycle_dry_run=cycle_dry_run,
        interval_minutes=interval_minutes,
        enable_learning=enable_learning,
        discovery_minutes=discovery_minutes,
        learning_minutes=learning_minutes,
        execution_timeout_seconds=execution_timeout_seconds,
        start_timeout_seconds=start_timeout_seconds,
        overlap_policy=overlap_policy,
        catchup_window_seconds=catchup_window_seconds,
        temporal_report_path=temporal_report_path,
        report_path=report_path,
        max_heartbeat_age_seconds=max_heartbeat_age_seconds,
        require_running=require_running,
        require_healthy=require_healthy,
        require_orphan_free=require_orphan_free,
        require_startup=require_startup,
        strict_audit=strict_audit,
        cleanup_mcp=cleanup_mcp,
        force=force,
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
    """Dispatch control-plane action."""
    action = str(args.action).strip().lower()
    if action not in VALID_ACTIONS:
        raise typer.BadParameter(
            'action must be one of: start, stop, restart, status, reap-orphans, doctor, recover'
        )

    root = repo_root()
    report_path = resolve_repo_path(root, str(args.report_path))

    if action in {'start', 'stop', 'restart', 'status'}:
        payload = _run_lifecycle_action(action=action, args=args)
    elif action == 'reap-orphans':
        payload = _run_reap_orphans(
            force=bool(args.force),
            max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds),
        )
    elif action == 'doctor':
        payload = _run_doctor(
            args=args,
            require_running=bool(args.require_running),
            require_healthy=bool(args.require_healthy),
            require_orphan_free=bool(args.require_orphan_free),
            require_startup=bool(args.require_startup),
            strict_audit=bool(args.strict_audit),
            cleanup_mcp=bool(args.cleanup_mcp),
        )
    else:
        payload = _run_recover(
            args=args,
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
            **payload,
        },
    )
    return int(payload.get('exit_code', 1))


def _run_lifecycle_action(*, action: str, args: SimpleNamespace) -> Dict[str, object]:
    """Run Temporal lifecycle action via schedule manager."""
    if action == 'start':
        temporal = _run_temporal_action(action='apply', args=args)
        return {
            'exit_code': int(temporal.get('exit_code', 1)),
            'issues': list(temporal.get('issues') or []),
            'temporal': temporal,
            'scheduler_status': _scheduler_status(
                max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds)
            ),
            'windows_scheduler_tasks': _inspect_windows_scheduler_tasks(),
        }
    if action == 'stop':
        temporal = _run_temporal_action(action='remove', args=args)
        return {
            'exit_code': int(temporal.get('exit_code', 1)),
            'issues': list(temporal.get('issues') or []),
            'temporal': temporal,
            'scheduler_status': _scheduler_status(
                max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds)
            ),
            'windows_scheduler_tasks': _inspect_windows_scheduler_tasks(),
        }
    if action == 'restart':
        remove_payload = _run_temporal_action(action='remove', args=args)
        apply_payload = _run_temporal_action(action='apply', args=args)
        issues = []
        if int(remove_payload.get('exit_code', 1)) != 0:
            issues.append('temporal_remove_failed')
        if int(apply_payload.get('exit_code', 1)) != 0:
            issues.append('temporal_apply_failed')
        return {
            'exit_code': 0 if not issues else 1,
            'issues': issues,
            'remove': remove_payload,
            'apply': apply_payload,
            'scheduler_status': _scheduler_status(
                max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds)
            ),
            'windows_scheduler_tasks': _inspect_windows_scheduler_tasks(),
        }

    temporal = _run_temporal_action(
        action='status',
        args=args,
        require_present=bool(args.require_running),
        require_active=bool(args.require_healthy),
    )
    return {
        'exit_code': int(temporal.get('exit_code', 1)),
        'issues': list(temporal.get('issues') or []),
        'temporal': temporal,
        'scheduler_status': _scheduler_status(
            max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds)
        ),
        'windows_scheduler_tasks': _inspect_windows_scheduler_tasks(),
    }


def _run_temporal_action(
    *,
    action: str,
    args: SimpleNamespace,
    require_present: Optional[bool] = None,
    require_active: Optional[bool] = None,
) -> Dict[str, object]:
    """Execute manage_temporal_schedules action with propagated options."""
    defaults = dict(vars(manage_temporal_schedules._DEFAULTS))
    temporal_args = SimpleNamespace(**defaults)
    temporal_args.action = action
    temporal_args.address = str(args.address)
    temporal_args.namespace = str(args.namespace)
    temporal_args.task_queue = str(args.task_queue)
    temporal_args.workflow_name = str(args.workflow_name)
    temporal_args.schedule_prefix = str(args.schedule_prefix)
    temporal_args.temporal_jobs = str(args.temporal_jobs)
    temporal_args.profile = str(args.profile)
    temporal_args.cycle_stage = str(args.cycle_stage)
    temporal_args.verify_mode = str(args.verify_mode)
    temporal_args.cycle_executor_mode = str(args.cycle_executor_mode)
    temporal_args.cycle_dry_run = bool(args.cycle_dry_run)
    temporal_args.interval_minutes = int(args.interval_minutes)
    temporal_args.enable_learning = bool(args.enable_learning)
    temporal_args.discovery_minutes = int(
        getattr(
            args,
            'discovery_minutes',
            getattr(manage_temporal_schedules._DEFAULTS, 'discovery_minutes', 180),
        )
    )
    temporal_args.learning_minutes = int(args.learning_minutes)
    temporal_args.execution_timeout_seconds = int(args.execution_timeout_seconds)
    temporal_args.start_timeout_seconds = int(args.start_timeout_seconds)
    temporal_args.overlap_policy = str(args.overlap_policy)
    temporal_args.catchup_window_seconds = int(args.catchup_window_seconds)
    temporal_args.report_path = str(args.temporal_report_path)
    temporal_args.require_present = bool(args.require_running)
    temporal_args.require_active = bool(args.require_healthy)
    if require_present is not None:
        temporal_args.require_present = bool(require_present)
    if require_active is not None:
        temporal_args.require_active = bool(require_active)

    report_path = resolve_repo_path(repo_root(), str(temporal_args.report_path))
    code = int(manage_temporal_schedules._run(temporal_args))  # noqa: SLF001
    report = _read_json(report_path)
    issues = []
    if isinstance(report, dict):
        issues.extend(str(item) for item in list(report.get('issues') or []))
    if code != 0 and not issues:
        issues.append('temporal_schedule_action_failed')
    return {
        'action': action,
        'exit_code': code,
        'issues': _dedupe_items(issues),
        'report_path': str(report_path),
        'report': report if isinstance(report, dict) else {},
    }


def _run_doctor(  # noqa: PLR0913
    *,
    args: SimpleNamespace,
    require_running: bool,
    require_healthy: bool,
    require_orphan_free: bool,
    require_startup: bool,
    strict_audit: bool,
    cleanup_mcp: bool,
) -> Dict[str, object]:
    """Run consolidated Temporal-first doctor checks."""
    temporal = _run_temporal_action(
        action='doctor',
        args=args,
        require_present=require_running,
        require_active=require_healthy,
    )
    scheduler_status = _scheduler_status(
        max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds)
    )
    windows_scheduler_tasks = _inspect_windows_scheduler_tasks()

    audit_defaults = dict(vars(audit_process_lifecycle._DEFAULTS))
    audit_args = SimpleNamespace(**audit_defaults)
    audit_args.strict = bool(strict_audit)
    audit_ran = bool(strict_audit)
    audit_code = int(audit_process_lifecycle._run(audit_args)) if audit_ran else 0  # noqa: SLF001
    audit_snapshot = _read_audit_snapshot(audit_args)
    if not isinstance(audit_snapshot, dict):
        audit_snapshot = {}
    audit_snapshot.setdefault('strict', bool(strict_audit))
    audit_snapshot.setdefault('ran', audit_ran)

    cleanup = _mcp_cleanup(clean=cleanup_mcp)

    issues: List[str] = []
    if int(temporal.get('exit_code', 1)) != 0:
        issues.append('temporal_schedule_doctor_failed')
    if bool(require_orphan_free):
        if str(scheduler_status.get('process_query_error') or '').strip():
            issues.append('host_process_query_failed')
        if (
            bool(scheduler_status.get('running'))
            or int(scheduler_status.get('orphan_count', 0)) > 0
        ):
            issues.append('host_local_scheduler_residue_detected')
        if bool(windows_scheduler_tasks.get('supported', False)):
            if int(windows_scheduler_tasks.get('query_exit_code', 0)) != 0:
                issues.append('host_windows_scheduler_task_query_failed')
            elif bool(windows_scheduler_tasks.get('detected')):
                issues.append('host_windows_scheduler_tasks_detected')
    if bool(require_startup):
        issues.append('host_startup_registration_forbidden_docker_only_policy')
    if bool(strict_audit) and int(audit_code) != 0:
        issues.append('process_lifecycle_audit_failed')
    if int(cleanup.get('exit_code', 0)) != 0:
        issues.append('mcp_cleanup_failed')

    issues = _dedupe_items(issues)
    emit_line(
        'Autonomy doctor: temporal_ok={0} host_running={1} host_orphans={2} windows_tasks={3}'.format(
            int(temporal.get('exit_code', 1)) == 0,
            bool(scheduler_status.get('running')),
            int(scheduler_status.get('orphan_count', 0)),
            len(list(windows_scheduler_tasks.get('detected') or [])),
        )
    )
    return {
        'exit_code': 0 if not issues else 1,
        'issues': issues,
        'temporal': temporal,
        'scheduler_status': scheduler_status,
        'windows_scheduler_tasks': windows_scheduler_tasks,
        'audit_exit_code': audit_code,
        'audit_ran': audit_ran,
        'audit_snapshot': audit_snapshot,
        'mcp_cleanup': cleanup,
    }


def _run_recover(  # noqa: PLR0913
    *,
    args: SimpleNamespace,
    require_running: bool,
    require_healthy: bool,
    require_orphan_free: bool,
    require_startup: bool,
    cleanup_mcp: bool,
    force: bool,
) -> Dict[str, object]:
    """Run recover sequence: clean host residue -> reset schedules -> doctor."""
    steps: Dict[str, object] = {}
    reap = _run_reap_orphans(
        force=force,
        max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds),
    )
    steps['reap_orphans'] = reap
    if int(reap.get('exit_code', 1)) != 0:
        return {'exit_code': 1, 'steps': steps, 'issues': ['host_residue_cleanup_failed']}

    remove_temporal = _run_temporal_action(action='remove', args=args)
    steps['remove_temporal'] = remove_temporal
    if int(remove_temporal.get('exit_code', 1)) != 0:
        return {'exit_code': 1, 'steps': steps, 'issues': ['temporal_remove_failed']}

    apply_temporal = _run_temporal_action(action='apply', args=args)
    steps['apply_temporal'] = apply_temporal
    if int(apply_temporal.get('exit_code', 1)) != 0:
        return {'exit_code': 1, 'steps': steps, 'issues': ['temporal_apply_failed']}

    doctor = _run_doctor(
        args=args,
        require_running=require_running,
        require_healthy=require_healthy,
        require_orphan_free=require_orphan_free,
        require_startup=require_startup,
        strict_audit=False,
        cleanup_mcp=cleanup_mcp,
    )
    steps['doctor'] = doctor
    return {
        'exit_code': int(doctor.get('exit_code', 1)),
        'steps': steps,
        'issues': list(doctor.get('issues') or []),
    }


def _run_reap_orphans(*, force: bool, max_heartbeat_age_seconds: int) -> Dict[str, object]:
    """Clean host scheduler residues and optionally terminate legacy processes."""
    before = _scheduler_status(max_heartbeat_age_seconds=max_heartbeat_age_seconds)
    terminate = _terminate_legacy_processes(force=force)
    windows_cleanup = _disable_windows_scheduler_tasks()
    file_cleanup = _remove_host_residue_files()
    after = _scheduler_status(max_heartbeat_age_seconds=max_heartbeat_age_seconds)

    issues: List[str] = []
    if int(terminate.get('exit_code', 0)) != 0:
        issues.append('legacy_process_termination_failed')
    if int(windows_cleanup.get('exit_code', 0)) != 0:
        issues.append('windows_scheduler_task_disable_failed')
    if int(file_cleanup.get('exit_code', 0)) != 0:
        issues.append('legacy_residue_file_cleanup_failed')
    if str(after.get('process_query_error') or before.get('process_query_error') or '').strip():
        issues.append('host_process_query_failed')
    if bool(after.get('running')) or int(after.get('orphan_count', 0)) > 0:
        issues.append('host_local_scheduler_residue_detected')

    return {
        'exit_code': 0 if not issues else 1,
        'issues': issues,
        'before': before,
        'after': after,
        'process_cleanup': terminate,
        'windows_scheduler_cleanup': windows_cleanup,
        'file_cleanup': file_cleanup,
    }


def _scheduler_status(*, max_heartbeat_age_seconds: int) -> Dict[str, object]:
    """Collect host-local legacy scheduler residue status."""
    root = repo_root()
    residue_paths = [str(path) for path in _collect_legacy_residue_paths(root)]

    external_paths: List[str] = []
    for raw in EXTERNAL_STARTUP_RESIDUE_PATHS:
        candidate = Path(raw).expanduser()
        if candidate.exists():
            external_paths.append(str(candidate))

    process_query_error = ''
    try:
        processes = _detect_legacy_processes()
    except RuntimeError as exc:
        processes = []
        process_query_error = str(exc)
    heartbeat_path = resolve_repo_path(root, AUTONOMY_HEARTBEAT_JSON)
    heartbeat_age = _heartbeat_age_seconds(heartbeat_path)

    running = bool(processes)
    orphan_count = len(processes)
    if process_query_error:
        healthy = False
    elif running:
        healthy = heartbeat_age is not None and float(heartbeat_age) <= float(
            max_heartbeat_age_seconds
        )
    else:
        healthy = not residue_paths and not external_paths

    return {
        'running': running,
        'healthy': bool(healthy),
        'orphan_count': orphan_count,
        'heartbeat_path': str(heartbeat_path),
        'heartbeat_age_seconds': heartbeat_age,
        'detected_pids': [int(item['pid']) for item in processes],
        'detected_commands': [str(item['command']) for item in processes],
        'process_query_error': process_query_error or None,
        'legacy_files_present': residue_paths,
        'startup_files_present': external_paths,
    }


def _detect_legacy_processes() -> List[Dict[str, object]]:
    """Detect legacy local scheduler processes by command-line signatures."""
    current_pid = os.getpid()
    rows = _list_process_rows()
    out: List[Dict[str, object]] = []
    signatures = tuple(token.lower() for token in LEGACY_PROCESS_SIGNATURES)
    for pid, command_line in rows:
        if pid <= 0 or pid == current_pid:
            continue
        lowered = command_line.lower()
        if not any(token in lowered for token in signatures):
            continue
        out.append({'pid': int(pid), 'command': _truncate(command_line, 400)})
    out.sort(key=lambda row: int(row.get('pid', 0)))
    return out


def _is_windows_host() -> bool:
    """Return True when the current host uses Windows process tooling."""
    return os.name == 'nt'


def _list_process_rows() -> List[Tuple[int, str]]:
    """Return (pid, command-line) rows for current platform."""
    if _is_windows_host():
        result = run_command(
            [
                _resolve_windows_powershell(),
                '-NoProfile',
                '-Command',
                (
                    '[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;'
                    'Get-CimInstance Win32_Process | '
                    'Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress'
                ),
            ],
            check=False,
            capture_output=True,
        )
        if int(result.returncode) != 0:
            return []
        payload = _parse_json(result.stdout or '')
        if isinstance(payload, dict):
            payload = [payload]
        rows: List[Tuple[int, str]] = []
        if isinstance(payload, list):
            for item in payload:
                if not isinstance(item, dict):
                    continue
                pid = item.get('ProcessId')
                command_line = item.get('CommandLine')
                if not isinstance(pid, int):
                    continue
                rows.append((pid, str(command_line or '')))
        return rows

    result = run_command(['ps', '-eo', 'pid=,args='], check=False, capture_output=True)
    if int(result.returncode) != 0:
        return []
    rows = []
    for line in (result.stdout or '').splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        parts = stripped.split(None, 1)
        try:
            pid = int(parts[0])
        except (ValueError, IndexError):
            continue
        command_line = parts[1] if len(parts) > 1 else ''
        rows.append((pid, command_line))
    return rows


def _resolve_windows_powershell() -> str:
    """Resolve a usable PowerShell executable on Windows hosts."""
    return str(resolve_windows_powershell_host())


def _terminate_legacy_processes(*, force: bool) -> Dict[str, object]:
    """Terminate detected legacy scheduler processes when force is enabled."""
    detected = _detect_legacy_processes()
    targets = [int(item['pid']) for item in detected]
    if not force:
        return {'exit_code': 0, 'cleaned': False, 'targets': len(targets), 'pids': targets}

    killed: List[int] = []
    failed: List[int] = []
    for pid in targets:
        if _kill_pid(pid):
            killed.append(pid)
        else:
            failed.append(pid)
    return {
        'exit_code': 0 if not failed else 1,
        'cleaned': True,
        'targets': len(targets),
        'killed': killed,
        'failed': failed,
    }


def _kill_pid(pid: int) -> bool:
    """Best-effort cross-platform PID termination."""
    if _is_windows_host():
        result = run_command(
            ['taskkill', '/PID', str(pid), '/F'],
            check=False,
            capture_output=True,
        )
        return int(result.returncode) == 0
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        return False
    return True


def _heartbeat_age_seconds(path: Path) -> Optional[float]:
    """Return heartbeat age seconds from JSON payload or file mtime."""
    if not path.exists():
        return None
    now = datetime.now(timezone.utc)
    payload = _read_json(path)
    if isinstance(payload, dict):
        for key in ('updated_at', 'heartbeat_at', 'timestamp'):
            value = payload.get(key)
            if not isinstance(value, str) or not value.strip():
                continue
            parsed = _parse_utc(value)
            if parsed is None:
                continue
            return max(0.0, (now - parsed).total_seconds())
    try:
        mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        return max(0.0, (now - mtime).total_seconds())
    except OSError:
        return None


def _parse_utc(value: str) -> Optional[datetime]:
    """Parse UTC timestamp string."""
    raw = value.strip()
    if not raw:
        return None
    try:
        if raw.endswith('Z'):
            return datetime_fromisoformat(raw[:-1] + '+00:00').astimezone(timezone.utc)
        parsed = datetime_fromisoformat(raw)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def _inspect_windows_scheduler_tasks() -> Dict[str, object]:
    """Inspect Windows scheduled tasks outside Docker-first runtime ownership."""
    snapshot: Dict[str, object] = {
        'supported': _is_windows_host(),
        'task_signatures': list(WINDOWS_TASK_SIGNATURES),
        'query_exit_code': 0,
        'query_error': '',
        'detected': [],
    }
    if not _is_windows_host():
        snapshot['query_error'] = 'not_windows'
        return snapshot

    result = run_command(
        ['schtasks', '/Query', '/FO', 'CSV', '/NH'],
        check=False,
        capture_output=True,
    )
    snapshot['query_exit_code'] = int(result.returncode)
    if int(result.returncode) != 0:
        snapshot['query_error'] = str(result.stderr or result.stdout or '').strip()
        return snapshot

    signatures = tuple(token.lower() for token in WINDOWS_TASK_SIGNATURES)
    detected: List[str] = []
    for row in csv_reader((result.stdout or '').splitlines()):
        if not row:
            continue
        task_name = str(row[0]).strip().strip('"')
        if not task_name:
            continue
        normalized = task_name if task_name.startswith('\\') else '\\' + task_name
        leaf = normalized.split('\\')[-1].lower()
        if any(leaf.startswith(token) for token in signatures):
            detected.append(normalized)
    snapshot['detected'] = sorted(set(detected))
    return snapshot


def _disable_windows_scheduler_tasks() -> Dict[str, object]:
    """Disable detected Windows scheduler tasks to prevent unmanaged triggers."""
    snapshot = _inspect_windows_scheduler_tasks()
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

    records: List[Dict[str, object]] = []
    disabled: List[str] = []
    failed: List[str] = []
    for task_name in list(snapshot.get('detected') or []):
        result = run_command(
            ['schtasks', '/Change', '/TN', str(task_name), '/DISABLE'],
            check=False,
            capture_output=True,
        )
        code = int(result.returncode)
        stdout = str(result.stdout or '')
        stderr = str(result.stderr or '')
        missing = 'cannot find' in (stdout + '\n' + stderr).lower()
        records.append(
            {
                'task': task_name,
                'exit_code': code,
                'stdout': stdout,
                'stderr': stderr,
            }
        )
        if code == 0 or missing:
            disabled.append(str(task_name))
        else:
            failed.append(str(task_name))
    return {
        'exit_code': 0 if not failed else 1,
        'records': records,
        'detected': list(snapshot.get('detected') or []),
        'disabled': disabled,
        'failed': failed,
    }


def _remove_host_residue_files() -> Dict[str, object]:
    """Remove known host-local scheduler residue files."""
    root = repo_root()
    targets = list(_collect_legacy_residue_paths(root))
    targets.extend(Path(raw).expanduser() for raw in EXTERNAL_STARTUP_RESIDUE_PATHS)

    removed: List[str] = []
    failed: List[str] = []
    for path in targets:
        if not path.exists():
            continue
        try:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
            removed.append(str(path))
        except OSError:
            failed.append(str(path))
    return {'exit_code': 0 if not failed else 1, 'removed': removed, 'failed': failed}


def _collect_legacy_residue_paths(root: Path) -> List[Path]:
    """Collect known and pattern-matched host residue paths for local scheduler cleanup."""
    paths: List[Path] = []
    for rel in LEGACY_RESIDUE_PATHS:
        candidate = resolve_repo_path(root, rel)
        if candidate.exists() and candidate not in paths:
            paths.append(candidate)
    for pattern in LEGACY_RESIDUE_GLOBS:
        for candidate in root.glob(pattern):
            if candidate.exists() and candidate not in paths:
                paths.append(candidate)
    return paths


def _mcp_cleanup(*, clean: bool) -> Dict[str, object]:
    """List or terminate memory-MCP processes."""
    targets = cleanup_mcp_memory_processes._collect_target_pids(  # noqa: SLF001
        cleanup_mcp_memory_processes._list_processes(),  # noqa: SLF001
        os.getpid(),
    )
    if not clean:
        return {'exit_code': 0, 'cleaned': False, 'targets': len(targets), 'pids': targets}
    failures: List[int] = []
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


def _read_audit_snapshot(args: SimpleNamespace) -> Dict[str, object]:
    """Read condensed process-lifecycle audit snapshot for doctor reports."""
    root = repo_root()
    report_path = resolve_repo_path(root, str(args.output_json_path))
    if not report_path.exists():
        return {'report_path': str(report_path), 'available': False}
    payload = _read_json(report_path)
    if not isinstance(payload, dict):
        return {'report_path': str(report_path), 'available': False, 'error': 'invalid_payload'}
    findings = payload.get('findings') if isinstance(payload, dict) else None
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


def _parse_json(raw: str) -> object:
    """Parse JSON payload defensively."""
    text = str(raw or '').strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except ValueError:
        return {}


def _read_json(path: Path) -> object:
    """Read JSON payload from file path."""
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding='utf-8', errors='replace'))
    except (OSError, ValueError):
        return {}


def _write_report(path: Path, payload: Dict[str, object]) -> None:
    """Write report JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _dedupe_items(values: Sequence[str]) -> List[str]:
    """Return order-preserving unique strings."""
    return normalize_and_dedupe_strings(values, strip=True, drop_empty=True)


def _truncate(text: str, limit: int) -> str:
    """Truncate long command lines to stable report size."""
    raw = str(text)
    return raw if len(raw) <= limit else raw[:limit] + '...[truncated]...'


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

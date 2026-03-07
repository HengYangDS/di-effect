"""Run a cross-platform local scheduler for unattended single-agent autonomy."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import json
import os
import subprocess
import sys
import uuid
from contextlib import suppress
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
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
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from scripts.maintenance.process_lifecycle import _pid_is_alive as _process_pid_is_alive

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    profile='daily',
    cycle_phase='full',
    cycle_dry_run=False,
    verify_mode='fast',
    interval_minutes=30,
    heartbeat_seconds=60,
    once=False,
    enable_dirty_poll=True,
    dirty_poll_minutes=10,
    enable_learning=True,
    learning_minutes=180,
    max_consecutive_failures=4,
    cooldown_minutes=30,
    lock_stale_minutes=240,
    lock_path='var/tools/autonomy/locks/local_scheduler.lock',
    stop_signal_path='var/tools/autonomy/locks/local_scheduler.stop',
    heartbeat_path='var/artifacts/autonomy/heartbeat.json',
    scheduler_report_path='var/artifacts/autonomy/scheduler_runs.jsonl',
    scheduler_state_path='var/artifacts/autonomy/scheduler_state.json',
    jobstore_path='var/tools/autonomy/scheduler/jobs.sqlite',
    cycle_command_module='scripts.maintenance.run_single_agent_orchestrator',
    temporal_shadow_enabled=False,
    temporal_shadow_jobs='dirty_poll,learning_tune',
    temporal_shadow_read_only=True,
    temporal_shadow_address='host.docker.internal:7233',
    temporal_shadow_namespace='default',
    temporal_shadow_task_queue='di-effect-shadow',
    temporal_shadow_execution_timeout_seconds=1800,
    temporal_shadow_start_timeout_seconds=10,
    temporal_shadow_report_path='var/artifacts/autonomy/temporal_shadow_dispatch.jsonl',
)
_SCHEDULER_RUNTIME_STATE: Dict[str, Optional[Dict[str, object]]] = {'runtime': None}
_TEMPORAL_SHADOW_TUNE_OUTPUT_JSON = 'var/artifacts/skills/opportunity_weights.shadow.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run local APScheduler loop for autonomous evolution.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    profile: str = typer.Option(
        _DEFAULTS.profile,
        '--profile',
        help='Profile forwarded to the orchestrator cycle.',
    ),
    cycle_phase: str = typer.Option(
        _DEFAULTS.cycle_phase,
        '--cycle-phase',
        help='Phase forwarded to orchestrator: full|scout|architect|executor|verifier|governor|curator.',
    ),
    cycle_dry_run: bool = typer.Option(
        _DEFAULTS.cycle_dry_run,
        '--cycle-dry-run',
        help='Forward --dry-run to orchestrator cycle command.',
    ),
    verify_mode: str = typer.Option(
        _DEFAULTS.verify_mode,
        '--verify-mode',
        help='Verifier mode forwarded to the orchestrator cycle.',
    ),
    interval_minutes: int = typer.Option(
        _DEFAULTS.interval_minutes,
        '--interval-minutes',
        min=1,
        help='Main autonomy cycle interval in minutes.',
    ),
    heartbeat_seconds: int = typer.Option(
        _DEFAULTS.heartbeat_seconds,
        '--heartbeat-seconds',
        min=10,
        help='Heartbeat update interval in seconds.',
    ),
    once: bool = typer.Option(
        _DEFAULTS.once,
        '--once',
        help='Run one autonomy cycle and exit.',
    ),
    enable_dirty_poll: bool = typer.Option(
        _DEFAULTS.enable_dirty_poll,
        '--enable-dirty-poll/--disable-dirty-poll',
        help='Enable periodic run_autonomous_if_dirty --once polling.',
    ),
    dirty_poll_minutes: int = typer.Option(
        _DEFAULTS.dirty_poll_minutes,
        '--dirty-poll-minutes',
        min=1,
        help='Dirty-poll interval in minutes.',
    ),
    enable_learning: bool = typer.Option(
        _DEFAULTS.enable_learning,
        '--enable-learning/--disable-learning',
        help='Enable periodic learning/tuning task.',
    ),
    learning_minutes: int = typer.Option(
        _DEFAULTS.learning_minutes,
        '--learning-minutes',
        min=10,
        help='Learning job interval in minutes.',
    ),
    max_consecutive_failures: int = typer.Option(
        _DEFAULTS.max_consecutive_failures,
        '--max-consecutive-failures',
        min=1,
        help='Open circuit after this many consecutive failing jobs.',
    ),
    cooldown_minutes: int = typer.Option(
        _DEFAULTS.cooldown_minutes,
        '--cooldown-minutes',
        min=1,
        help='Circuit-open cooldown before jobs are attempted again.',
    ),
    lock_stale_minutes: int = typer.Option(
        _DEFAULTS.lock_stale_minutes,
        '--lock-stale-minutes',
        min=1,
        help='Reap stale scheduler lock when owner PID is dead and lock age exceeds this threshold.',
    ),
    lock_path: str = typer.Option(
        _DEFAULTS.lock_path,
        '--lock-path',
        help='Process lock file path.',
    ),
    stop_signal_path: str = typer.Option(
        _DEFAULTS.stop_signal_path,
        '--stop-signal-path',
        help='Stop-signal file path used for graceful shutdown requests.',
    ),
    heartbeat_path: str = typer.Option(
        _DEFAULTS.heartbeat_path,
        '--heartbeat-path',
        help='Heartbeat JSON path.',
    ),
    scheduler_report_path: str = typer.Option(
        _DEFAULTS.scheduler_report_path,
        '--scheduler-report-path',
        help='Scheduler job execution JSONL path.',
    ),
    scheduler_state_path: str = typer.Option(
        _DEFAULTS.scheduler_state_path,
        '--scheduler-state-path',
        help='Scheduler state JSON path.',
    ),
    jobstore_path: str = typer.Option(
        _DEFAULTS.jobstore_path,
        '--jobstore-path',
        help='APScheduler SQLite jobstore path.',
    ),
    cycle_command_module: str = typer.Option(
        _DEFAULTS.cycle_command_module,
        '--cycle-command-module',
        help='Module path used for the autonomy cycle command.',
    ),
    temporal_shadow_enabled: bool = typer.Option(
        _DEFAULTS.temporal_shadow_enabled,
        '--temporal-shadow-enabled/--no-temporal-shadow-enabled',
        help='Submit selected APScheduler job executions to Temporal shadow workflow.',
    ),
    temporal_shadow_jobs: str = typer.Option(
        _DEFAULTS.temporal_shadow_jobs,
        '--temporal-shadow-jobs',
        help='Comma-separated job names to submit in shadow mode.',
    ),
    temporal_shadow_read_only: bool = typer.Option(
        _DEFAULTS.temporal_shadow_read_only,
        '--temporal-shadow-read-only/--no-temporal-shadow-read-only',
        help='Rewrite known shadow commands to read-only form to avoid side effects.',
    ),
    temporal_shadow_address: str = typer.Option(
        _DEFAULTS.temporal_shadow_address,
        '--temporal-shadow-address',
        help='Temporal server address for shadow workflow submission.',
    ),
    temporal_shadow_namespace: str = typer.Option(
        _DEFAULTS.temporal_shadow_namespace,
        '--temporal-shadow-namespace',
        help='Temporal namespace used for shadow workflows.',
    ),
    temporal_shadow_task_queue: str = typer.Option(
        _DEFAULTS.temporal_shadow_task_queue,
        '--temporal-shadow-task-queue',
        help='Temporal task queue used for shadow workflows.',
    ),
    temporal_shadow_execution_timeout_seconds: int = typer.Option(
        _DEFAULTS.temporal_shadow_execution_timeout_seconds,
        '--temporal-shadow-execution-timeout-seconds',
        min=30,
        help='Temporal shadow workflow execution timeout in seconds.',
    ),
    temporal_shadow_start_timeout_seconds: int = typer.Option(
        _DEFAULTS.temporal_shadow_start_timeout_seconds,
        '--temporal-shadow-start-timeout-seconds',
        min=1,
        help='Timeout in seconds for workflow start RPC.',
    ),
    temporal_shadow_report_path: str = typer.Option(
        _DEFAULTS.temporal_shadow_report_path,
        '--temporal-shadow-report-path',
        help='JSONL report path for Temporal shadow dispatch rows.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run local scheduler."""
    args = SimpleNamespace(
        profile=profile,
        cycle_phase=cycle_phase,
        cycle_dry_run=cycle_dry_run,
        verify_mode=verify_mode,
        interval_minutes=interval_minutes,
        heartbeat_seconds=heartbeat_seconds,
        once=once,
        enable_dirty_poll=enable_dirty_poll,
        dirty_poll_minutes=dirty_poll_minutes,
        enable_learning=enable_learning,
        learning_minutes=learning_minutes,
        max_consecutive_failures=max_consecutive_failures,
        cooldown_minutes=cooldown_minutes,
        lock_stale_minutes=lock_stale_minutes,
        lock_path=lock_path,
        stop_signal_path=stop_signal_path,
        heartbeat_path=heartbeat_path,
        scheduler_report_path=scheduler_report_path,
        scheduler_state_path=scheduler_state_path,
        jobstore_path=jobstore_path,
        cycle_command_module=cycle_command_module,
        temporal_shadow_enabled=temporal_shadow_enabled,
        temporal_shadow_jobs=temporal_shadow_jobs,
        temporal_shadow_read_only=temporal_shadow_read_only,
        temporal_shadow_address=temporal_shadow_address,
        temporal_shadow_namespace=temporal_shadow_namespace,
        temporal_shadow_task_queue=temporal_shadow_task_queue,
        temporal_shadow_execution_timeout_seconds=temporal_shadow_execution_timeout_seconds,
        temporal_shadow_start_timeout_seconds=temporal_shadow_start_timeout_seconds,
        temporal_shadow_report_path=temporal_shadow_report_path,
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
    """Run once or start scheduler loop."""
    root = repo_root()
    runtime_scope = _runtime_scope()
    lock_path = _resolve_path(root, args.lock_path)
    stop_signal_path = _resolve_path(root, args.stop_signal_path)
    heartbeat_path = _resolve_path(root, args.heartbeat_path)
    report_path = _resolve_path(root, args.scheduler_report_path)
    state_path = _resolve_path(root, args.scheduler_state_path)
    jobstore_path = _resolve_path(root, args.jobstore_path)
    temporal_shadow_report_path = _resolve_path(
        root,
        str(getattr(args, 'temporal_shadow_report_path', _DEFAULTS.temporal_shadow_report_path)),
    )

    _clear_stop_signal(stop_signal_path)
    lock_fd = _acquire_lock(
        lock_path,
        stale_after_seconds=int(args.lock_stale_minutes) * 60,
        runtime_scope=runtime_scope,
    )
    if lock_fd is None:
        emit_line('Local scheduler lock is already held: {0}'.format(lock_path))
        return 2
    try:
        _write_heartbeat(
            heartbeat_path,
            {
                'status': 'starting',
                'updated_at': _utc_now(),
                'profile': str(args.profile).strip().lower(),
                'verify_mode': str(args.verify_mode).strip().lower(),
                'pid': os.getpid(),
                'runtime_scope': runtime_scope,
            },
        )
        if bool(args.once):
            return _run_cycle_once(
                root=root,
                args=args,
                report_path=report_path,
                heartbeat_path=heartbeat_path,
                temporal_shadow_report_path=temporal_shadow_report_path,
            )
        return _run_scheduler_loop(
            root=root,
            args=args,
            stop_signal_path=stop_signal_path,
            heartbeat_path=heartbeat_path,
            report_path=report_path,
            state_path=state_path,
            jobstore_path=jobstore_path,
            temporal_shadow_report_path=temporal_shadow_report_path,
        )
    finally:
        _release_lock(lock_path, lock_fd)


def _run_cycle_once(
    *,
    root: Path,
    args: SimpleNamespace,
    report_path: Path,
    heartbeat_path: Path,
    temporal_shadow_report_path: Path,
) -> int:
    """Run exactly one autonomy cycle without APScheduler."""
    job_name = 'single_agent_cycle_once'
    cycle_command = _build_cycle_command(args)
    if _should_dispatch_temporal_primary(args=args, job_name=job_name):
        started_at = _utc_now()
        dispatch = _submit_temporal_shadow_workflow(
            address=str(args.temporal_shadow_address),
            namespace=str(args.temporal_shadow_namespace),
            task_queue=str(args.temporal_shadow_task_queue),
            job_name=job_name,
            command=cycle_command,
            read_only=False,
            execution_timeout_seconds=int(args.temporal_shadow_execution_timeout_seconds),
            start_timeout_seconds=int(args.temporal_shadow_start_timeout_seconds),
            source_status='primary_dispatch',
        )
        exit_code = 0 if bool(dispatch.get('submitted')) else 1
        result = {
            'name': job_name,
            'started_at': started_at,
            'finished_at': _utc_now(),
            'exit_code': exit_code,
            'command': list(cycle_command),
            'stdout': '',
            'stderr': '',
            'status': (
                'offloaded_temporal_primary'
                if exit_code == 0
                else 'temporal_primary_dispatch_failed'
            ),
            'temporal_shadow': dispatch,
        }
        _append_jsonl(report_path, result)
        _append_temporal_shadow_row(
            temporal_shadow_report_path,
            {
                'name': '{0}_temporal_primary_dispatch'.format(job_name),
                'dispatch_mode': 'primary',
                'started_at': _utc_now(),
                'finished_at': _utc_now(),
                'source_job_name': job_name,
                'source_exit_code': exit_code,
                'dispatch': dispatch,
            },
        )
        emit_line(
            'Temporal primary dispatch {0} submitted={1}'.format(
                job_name,
                bool(dispatch.get('submitted')),
            )
        )
    else:
        result = _run_job_command(
            root=root,
            name=job_name,
            command=cycle_command,
            report_path=report_path,
        )
        if _should_dispatch_temporal_shadow(args=args, job_name=job_name):
            dispatch = _submit_temporal_shadow_workflow(
                address=str(args.temporal_shadow_address),
                namespace=str(args.temporal_shadow_namespace),
                task_queue=str(args.temporal_shadow_task_queue),
                job_name=job_name,
                command=cycle_command,
                read_only=bool(getattr(args, 'temporal_shadow_read_only', True)),
                execution_timeout_seconds=int(args.temporal_shadow_execution_timeout_seconds),
                start_timeout_seconds=int(args.temporal_shadow_start_timeout_seconds),
                source_status='success' if int(result.get('exit_code', 1)) == 0 else 'failed',
            )
            _append_temporal_shadow_row(
                temporal_shadow_report_path,
                {
                    'name': '{0}_temporal_shadow_dispatch'.format(job_name),
                    'dispatch_mode': 'shadow',
                    'started_at': _utc_now(),
                    'finished_at': _utc_now(),
                    'source_job_name': job_name,
                    'source_exit_code': int(result.get('exit_code', 1)),
                    'dispatch': dispatch,
                },
            )
            emit_line(
                'Temporal shadow dispatch {0} submitted={1}'.format(
                    job_name,
                    bool(dispatch.get('submitted')),
                )
            )
            result['temporal_shadow'] = dispatch
    _write_heartbeat(
        heartbeat_path,
        {
            'status': 'once_complete',
            'updated_at': _utc_now(),
            'last_job': result,
            'pid': os.getpid(),
            'runtime_scope': _runtime_scope(),
        },
    )
    return int(result.get('exit_code', 1))


def _run_scheduler_loop(  # noqa: PLR0913
    *,
    root: Path,
    args: SimpleNamespace,
    stop_signal_path: Path,
    heartbeat_path: Path,
    report_path: Path,
    state_path: Path,
    jobstore_path: Path,
    temporal_shadow_report_path: Path,
) -> int:
    """Start APScheduler loop with persistent SQLite jobstore."""
    scheduler_factory, jobstore_factory, import_error = _load_apscheduler()
    if scheduler_factory is None or jobstore_factory is None:
        emit_line('APScheduler runtime unavailable: {0}'.format(import_error or 'unknown error'))
        return 2

    jobstore_path.parent.mkdir(parents=True, exist_ok=True)
    jobstore_url = 'sqlite:///{0}'.format(jobstore_path.as_posix())
    scheduler = scheduler_factory(
        jobstores={'default': jobstore_factory(url=jobstore_url)},
        timezone='UTC',
    )
    health: Dict[str, object] = {
        'consecutive_failures': 0,
        'circuit_open_until': None,
        'last_failure_at': None,
        'last_failure_job': None,
        'max_consecutive_failures': int(args.max_consecutive_failures),
        'cooldown_minutes': int(args.cooldown_minutes),
    }
    control: Dict[str, object] = {'stop_requested': False}
    _set_scheduler_runtime(
        root=root,
        args=args,
        stop_signal_path=stop_signal_path,
        heartbeat_path=heartbeat_path,
        report_path=report_path,
        state_path=state_path,
        health=health,
        control=control,
        scheduler=scheduler,
        temporal_shadow_report_path=temporal_shadow_report_path,
    )
    stop_watch_seconds = max(2, min(10, int(args.heartbeat_seconds)))

    scheduler.add_job(
        _scheduler_job_heartbeat,
        trigger='interval',
        seconds=max(10, int(args.heartbeat_seconds)),
        id='heartbeat',
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=max(10, int(args.heartbeat_seconds) * 2),
    )
    scheduler.add_job(
        _scheduler_job_stop_signal,
        trigger='interval',
        seconds=stop_watch_seconds,
        id='stop_signal_watch',
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=max(10, stop_watch_seconds * 3),
    )

    scheduler.add_job(
        _scheduler_job_cycle,
        trigger='interval',
        minutes=int(args.interval_minutes),
        id='single_agent_cycle',
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=max(30, int(args.heartbeat_seconds) * 2),
    )

    if bool(args.enable_dirty_poll):
        scheduler.add_job(
            _scheduler_job_dirty_poll,
            trigger='interval',
            minutes=int(args.dirty_poll_minutes),
            id='dirty_poll',
            replace_existing=True,
            max_instances=1,
            coalesce=True,
            misfire_grace_time=max(30, int(args.heartbeat_seconds) * 2),
        )

    if bool(args.enable_learning):
        scheduler.add_job(
            _scheduler_job_learning,
            trigger='interval',
            minutes=int(args.learning_minutes),
            id='learning_tune',
            replace_existing=True,
            max_instances=1,
            coalesce=True,
            misfire_grace_time=max(60, int(args.heartbeat_seconds) * 3),
        )

    _write_state_file(
        state_path,
        {
            'updated_at': _utc_now(),
            'jobstore_path': str(jobstore_path),
            'jobs': ['heartbeat', 'stop_signal_watch', 'single_agent_cycle']
            + (['dirty_poll'] if bool(args.enable_dirty_poll) else [])
            + (['learning_tune'] if bool(args.enable_learning) else []),
            'status': 'running',
            'health': dict(health),
            'pid': os.getpid(),
            'runtime_scope': _runtime_scope(),
            'temporal_shadow': {
                'enabled': bool(getattr(args, 'temporal_shadow_enabled', False)),
                'jobs': _parse_temporal_shadow_jobs(str(getattr(args, 'temporal_shadow_jobs', ''))),
                'primary_enabled': bool(getattr(args, 'temporal_primary_enabled', False)),
                'primary_jobs': _parse_temporal_shadow_jobs(
                    str(getattr(args, 'temporal_primary_jobs', ''))
                ),
                'read_only': bool(getattr(args, 'temporal_shadow_read_only', True)),
                'address': str(getattr(args, 'temporal_shadow_address', '')),
                'namespace': str(getattr(args, 'temporal_shadow_namespace', '')),
                'task_queue': str(getattr(args, 'temporal_shadow_task_queue', '')),
                'report_path': str(temporal_shadow_report_path),
            },
        },
    )
    _write_heartbeat(
        heartbeat_path,
        {
            'status': 'running',
            'updated_at': _utc_now(),
            'pid': os.getpid(),
            'note': 'scheduler_started',
            'health': dict(health),
            'runtime_scope': _runtime_scope(),
        },
    )
    emit_line('Local scheduler started. Press Ctrl+C to stop.')
    try:
        scheduler.start()
    except KeyboardInterrupt:
        emit_line('Local scheduler interrupted by user.')
    finally:
        _clear_scheduler_runtime()
        _clear_stop_signal(stop_signal_path)
        _write_state_file(
            state_path,
            {
                'updated_at': _utc_now(),
                'status': 'stopped',
                'pid': os.getpid(),
                'runtime_scope': _runtime_scope(),
            },
        )
        _write_heartbeat(
            heartbeat_path,
            {
                'status': 'stopped',
                'updated_at': _utc_now(),
                'pid': os.getpid(),
                'runtime_scope': _runtime_scope(),
            },
        )
    return 0


def _set_scheduler_runtime(**runtime: object) -> None:
    """Store scheduler runtime context for module-level jobs."""
    _SCHEDULER_RUNTIME_STATE['runtime'] = dict(runtime)


def _clear_scheduler_runtime() -> None:
    """Clear scheduler runtime context."""
    _SCHEDULER_RUNTIME_STATE['runtime'] = None


def _scheduler_runtime() -> Dict[str, object]:
    """Return scheduler runtime context."""
    runtime = _SCHEDULER_RUNTIME_STATE.get('runtime')
    if not isinstance(runtime, dict):
        raise TypeError('scheduler runtime not initialized')
    return runtime


def _scheduler_health_snapshot() -> Dict[str, object]:
    """Read health snapshot from runtime context."""
    runtime = _scheduler_runtime()
    health = runtime.get('health')
    if not isinstance(health, dict):
        return {}
    return dict(health)


def _guarded_runtime_run(*, name: str, command: Sequence[str]) -> Dict[str, object]:
    """Run one scheduler job with circuit-breaker handling."""
    runtime = _scheduler_runtime()
    health = runtime.get('health')
    if not isinstance(health, dict):
        raise TypeError('scheduler health state missing')
    report_path = runtime.get('report_path')
    if not isinstance(report_path, Path):
        raise TypeError('scheduler report path missing')
    state_path = runtime.get('state_path')
    if not isinstance(state_path, Path):
        raise TypeError('scheduler state path missing')
    root = runtime.get('root')
    if not isinstance(root, Path):
        raise TypeError('scheduler root path missing')
    args = runtime.get('args')
    if not isinstance(args, SimpleNamespace):
        raise TypeError('scheduler args missing')
    temporal_shadow_report_path = runtime.get('temporal_shadow_report_path')
    if not isinstance(temporal_shadow_report_path, Path):
        raise TypeError('temporal shadow report path missing')

    if not _health_allows_run(health):
        skipped = {
            'name': name,
            'started_at': _utc_now(),
            'finished_at': _utc_now(),
            'exit_code': 0,
            'command': list(command),
            'stdout': '',
            'stderr': '',
            'status': 'skipped_circuit_open',
            'circuit_open_until': health.get('circuit_open_until'),
        }
        _append_jsonl(report_path, skipped)
        _write_state_file(
            state_path,
            {
                'updated_at': _utc_now(),
                'status': 'running',
                'pid': os.getpid(),
                'health': dict(health),
            },
        )
        return skipped

    if _should_dispatch_temporal_primary(args=args, job_name=name):
        started_at = _utc_now()
        dispatch = _submit_temporal_shadow_workflow(
            address=str(args.temporal_shadow_address),
            namespace=str(args.temporal_shadow_namespace),
            task_queue=str(args.temporal_shadow_task_queue),
            job_name=name,
            command=command,
            read_only=False,
            execution_timeout_seconds=int(args.temporal_shadow_execution_timeout_seconds),
            start_timeout_seconds=int(args.temporal_shadow_start_timeout_seconds),
            source_status='primary_dispatch',
        )
        exit_code = 0 if bool(dispatch.get('submitted')) else 1
        result = {
            'name': name,
            'started_at': started_at,
            'finished_at': _utc_now(),
            'exit_code': exit_code,
            'command': list(command),
            'stdout': '',
            'stderr': '',
            'status': (
                'offloaded_temporal_primary'
                if exit_code == 0
                else 'temporal_primary_dispatch_failed'
            ),
            'temporal_shadow': dispatch,
        }
        _append_jsonl(report_path, result)
        _append_temporal_shadow_row(
            temporal_shadow_report_path,
            {
                'name': '{0}_temporal_primary_dispatch'.format(name),
                'dispatch_mode': 'primary',
                'started_at': _utc_now(),
                'finished_at': _utc_now(),
                'source_job_name': name,
                'source_exit_code': exit_code,
                'dispatch': dispatch,
            },
        )
        emit_line(
            'Temporal primary dispatch {0} submitted={1}'.format(
                name,
                bool(dispatch.get('submitted')),
            )
        )
    else:
        result = _run_job_command(root=root, name=name, command=command, report_path=report_path)
        if _should_dispatch_temporal_shadow(args=args, job_name=name):
            dispatch = _submit_temporal_shadow_workflow(
                address=str(args.temporal_shadow_address),
                namespace=str(args.temporal_shadow_namespace),
                task_queue=str(args.temporal_shadow_task_queue),
                job_name=name,
                command=command,
                read_only=bool(getattr(args, 'temporal_shadow_read_only', True)),
                execution_timeout_seconds=int(args.temporal_shadow_execution_timeout_seconds),
                start_timeout_seconds=int(args.temporal_shadow_start_timeout_seconds),
                source_status='success' if int(result.get('exit_code', 1)) == 0 else 'failed',
            )
            _append_temporal_shadow_row(
                temporal_shadow_report_path,
                {
                    'name': '{0}_temporal_shadow_dispatch'.format(name),
                    'dispatch_mode': 'shadow',
                    'started_at': _utc_now(),
                    'finished_at': _utc_now(),
                    'source_job_name': name,
                    'source_exit_code': int(result.get('exit_code', 1)),
                    'dispatch': dispatch,
                },
            )
            emit_line(
                'Temporal shadow dispatch {0} submitted={1}'.format(
                    name,
                    bool(dispatch.get('submitted')),
                )
            )
            result['temporal_shadow'] = dispatch
    _update_health(health=health, result=result)
    _write_state_file(
        state_path,
        {
            'updated_at': _utc_now(),
            'status': 'running',
            'pid': os.getpid(),
            'health': dict(health),
        },
    )
    return result


def _scheduler_job_cycle() -> None:
    """Run scheduled autonomy cycle and refresh heartbeat."""
    runtime = _scheduler_runtime()
    args = runtime.get('args')
    heartbeat_path = runtime.get('heartbeat_path')
    if not isinstance(args, SimpleNamespace) or not isinstance(heartbeat_path, Path):
        return
    result = _guarded_runtime_run(name='single_agent_cycle', command=_build_cycle_command(args))
    _write_heartbeat(
        heartbeat_path,
        {
            'status': 'running',
            'updated_at': _utc_now(),
            'last_job': result,
            'health': _scheduler_health_snapshot(),
            'pid': os.getpid(),
            'runtime_scope': _runtime_scope(),
        },
    )


def _scheduler_job_heartbeat() -> None:
    """Write periodic scheduler heartbeat."""
    runtime = _scheduler_runtime()
    heartbeat_path = runtime.get('heartbeat_path')
    if not isinstance(heartbeat_path, Path):
        return
    _write_heartbeat(
        heartbeat_path,
        {
            'status': 'running',
            'updated_at': _utc_now(),
            'pid': os.getpid(),
            'health': _scheduler_health_snapshot(),
            'runtime_scope': _runtime_scope(),
        },
    )


def _scheduler_job_stop_signal() -> None:
    """Watch stop-signal file and request scheduler shutdown."""
    runtime = _scheduler_runtime()
    stop_signal_path = runtime.get('stop_signal_path')
    state_path = runtime.get('state_path')
    heartbeat_path = runtime.get('heartbeat_path')
    control = runtime.get('control')
    if (
        not isinstance(stop_signal_path, Path)
        or not isinstance(state_path, Path)
        or not isinstance(heartbeat_path, Path)
        or not isinstance(control, dict)
    ):
        return
    if bool(control.get('stop_requested')):
        return
    if not stop_signal_path.exists():
        return

    control['stop_requested'] = True
    _write_state_file(
        state_path,
        {
            'updated_at': _utc_now(),
            'status': 'stopping',
            'pid': os.getpid(),
            'reason': 'stop_signal',
            'health': _scheduler_health_snapshot(),
            'runtime_scope': _runtime_scope(),
        },
    )
    _write_heartbeat(
        heartbeat_path,
        {
            'status': 'stopping',
            'updated_at': _utc_now(),
            'pid': os.getpid(),
            'reason': 'stop_signal',
            'health': _scheduler_health_snapshot(),
            'runtime_scope': _runtime_scope(),
        },
    )
    emit_line('Stop signal detected; shutting down local scheduler.')
    scheduler = runtime.get('scheduler')
    if scheduler is None:
        return
    with suppress(Exception):
        scheduler.shutdown(wait=False)


def _scheduler_job_dirty_poll() -> None:
    """Run dirty-poll cycle job."""
    runtime = _scheduler_runtime()
    args = runtime.get('args')
    if not isinstance(args, SimpleNamespace):
        return
    _guarded_runtime_run(
        name='dirty_poll',
        command=[
            sys.executable,
            '-m',
            'scripts.maintenance.run_autonomous_if_dirty',
            '--once',
            '--profile',
            str(args.profile).strip().lower(),
            '--continue-on-failure',
        ],
    )


def _scheduler_job_learning() -> None:
    """Run periodic learning and maintenance jobs."""
    _guarded_runtime_run(
        name='learning_tune',
        command=[
            sys.executable,
            '-m',
            'scripts.maintenance.tune_skill_opportunity_weights',
            '--profile',
            'unattended',
        ],
    )
    _guarded_runtime_run(
        name='learning_ingest',
        command=[
            sys.executable,
            '-m',
            'scripts.maintenance.ingest_external_knowledge',
        ],
    )
    _guarded_runtime_run(
        name='learning_memory_maintenance',
        command=[
            sys.executable,
            '-m',
            'scripts.maintenance.maintain_autonomy_memory',
        ],
    )


def _should_dispatch_temporal_shadow(*, args: SimpleNamespace, job_name: str) -> bool:
    """Return True when job should be submitted to Temporal shadow."""
    if not bool(getattr(args, 'temporal_shadow_enabled', False)):
        return False
    selected_jobs = _parse_temporal_shadow_jobs(str(getattr(args, 'temporal_shadow_jobs', '')))
    return str(job_name).strip() in selected_jobs


def _should_dispatch_temporal_primary(*, args: SimpleNamespace, job_name: str) -> bool:
    """Return True when job should be offloaded to Temporal primary execution."""
    if not bool(getattr(args, 'temporal_primary_enabled', False)):
        return False
    selected_jobs = _parse_temporal_shadow_jobs(str(getattr(args, 'temporal_primary_jobs', '')))
    return str(job_name).strip() in selected_jobs


def _parse_temporal_shadow_jobs(raw: str) -> List[str]:
    """Parse temporal-shadow job list preserving stable order."""
    selected: List[str] = []
    for token in str(raw).split(','):
        normalized = token.strip()
        if normalized and normalized not in selected:
            selected.append(normalized)
    return selected


def _submit_temporal_shadow_workflow(  # noqa: PLR0913
    *,
    address: str,
    namespace: str,
    task_queue: str,
    job_name: str,
    command: Sequence[str],
    execution_timeout_seconds: int,
    start_timeout_seconds: int,
    source_status: str,
    read_only: bool = True,
) -> Dict[str, object]:
    """Submit one shadow workflow execution to Temporal."""
    workflow_id = 'di-effect-shadow-{0}-{1}'.format(
        str(job_name).strip().replace('_', '-'),
        uuid.uuid4().hex,
    )
    source_command = [str(part) for part in command]
    shadow_command, command_rewrites = _rewrite_temporal_shadow_command(
        job_name=job_name,
        command=source_command,
        read_only=bool(read_only),
    )
    payload = {
        'job_name': str(job_name),
        'command': shadow_command,
        'source_command': source_command,
        'shadow_read_only': bool(read_only),
        'shadow_command_rewrites': list(command_rewrites),
        'source_status': str(source_status),
        'submitted_at': _utc_now(),
        'activity_timeout_seconds': max(30, int(execution_timeout_seconds)),
    }
    try:
        submitted = _run_async(
            _submit_temporal_shadow_workflow_async(
                address=str(address).strip(),
                namespace=str(namespace).strip(),
                task_queue=str(task_queue).strip(),
                workflow_id=workflow_id,
                payload=payload,
                execution_timeout_seconds=max(30, int(execution_timeout_seconds)),
                start_timeout_seconds=max(1, int(start_timeout_seconds)),
            )
        )
    except ImportError as exc:
        return {
            'submitted': False,
            'reason': 'temporalio_unavailable',
            'error': str(exc),
            'workflow_id': workflow_id,
            'address': address,
            'namespace': namespace,
            'task_queue': task_queue,
        }
    except Exception as exc:  # pragma: no cover - defensive
        return {
            'submitted': False,
            'reason': 'temporal_shadow_submit_failed',
            'error': str(exc),
            'workflow_id': workflow_id,
            'address': address,
            'namespace': namespace,
            'task_queue': task_queue,
        }
    return {
        'submitted': bool(submitted.get('submitted')),
        'reason': str(submitted.get('reason') or ''),
        'workflow_id': str(submitted.get('workflow_id') or workflow_id),
        'run_id': str(submitted.get('run_id') or ''),
        'address': str(address),
        'namespace': str(namespace),
        'task_queue': str(task_queue),
        'shadow_read_only': bool(read_only),
        'shadow_command_rewrites': list(command_rewrites),
    }


async def _submit_temporal_shadow_workflow_async(  # noqa: PLR0913
    *,
    address: str,
    namespace: str,
    task_queue: str,
    workflow_id: str,
    payload: Dict[str, object],
    execution_timeout_seconds: int,
    start_timeout_seconds: int,
) -> Dict[str, object]:
    """Submit one Temporal shadow workflow asynchronously."""
    from temporalio.client import Client

    async def _submit() -> Dict[str, object]:
        client = await Client.connect(address, namespace=namespace)
        handle = await client.start_workflow(
            'di-effect.shadow.command',
            payload,
            id=workflow_id,
            task_queue=task_queue,
            execution_timeout=timedelta(seconds=max(30, int(execution_timeout_seconds))),
        )
        return {
            'submitted': True,
            'reason': '',
            'workflow_id': workflow_id,
            'run_id': str(getattr(handle, 'first_execution_run_id', '') or ''),
        }

    return await asyncio.wait_for(_submit(), timeout=max(1, int(start_timeout_seconds)))


def _run_async(coro):  # type: ignore[no-untyped-def]
    """Run coroutine with Python 3.6+ compatibility."""
    runner = getattr(asyncio, 'run', None)
    if callable(runner):
        return runner(coro)
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        with suppress(Exception):
            loop.close()


def _append_temporal_shadow_row(path: Path, payload: Dict[str, object]) -> None:
    """Append temporal shadow dispatch row."""
    _append_jsonl(path, payload)


def _rewrite_temporal_shadow_command(
    *,
    job_name: str,
    command: Sequence[str],
    read_only: bool,
) -> Tuple[List[str], List[str]]:
    """Rewrite shadow command to read-only shape for known mutating lanes."""
    rewritten = [str(part) for part in command]
    if not bool(read_only):
        return rewritten, []
    rewrites: List[str] = []
    module_name = _command_module_name(rewritten)
    _ = job_name
    if (
        module_name
        in (
            'scripts.maintenance.run_autonomous_if_dirty',
            'scripts.maintenance.run_single_agent_orchestrator',
        )
        and '--dry-run' not in rewritten
    ):
        rewritten.append('--dry-run')
        rewrites.append('append:--dry-run')
    if module_name == 'scripts.maintenance.autonomous_evolve':
        while '--commit' in rewritten:
            rewritten.remove('--commit')
            rewrites.append('remove:--commit')
    if (
        module_name == 'scripts.maintenance.tune_skill_opportunity_weights'
        and '--output-json' not in rewritten
    ):
        rewritten.extend(['--output-json', _TEMPORAL_SHADOW_TUNE_OUTPUT_JSON])
        rewrites.append('append:--output-json')
    return rewritten, rewrites


def _command_module_name(command: Sequence[str]) -> str:
    """Extract python -m module name from command sequence."""
    normalized = [str(part).strip() for part in command if str(part).strip()]
    for index, token in enumerate(normalized[:-1]):
        if token == '-m':
            return normalized[index + 1]
    return ''


def _build_cycle_command(args: SimpleNamespace) -> List[str]:
    """Build cycle command executed by scheduler."""
    command = [
        sys.executable,
        '-m',
        str(args.cycle_command_module),
        '--phase',
        str(args.cycle_phase).strip().lower(),
        '--profile',
        str(args.profile).strip().lower(),
        '--verify-mode',
        str(args.verify_mode).strip().lower(),
        '--continue-on-failure',
    ]
    if bool(args.cycle_dry_run):
        command.append('--dry-run')
    return command


def _run_job_command(
    *,
    root: Path,
    name: str,
    command: Sequence[str],
    report_path: Path,
) -> Dict[str, object]:
    """Run one job command and append JSONL execution report."""
    started = _utc_now()
    result = run_command(list(command), cwd=root, check=False, capture_output=True)
    row = {
        'name': name,
        'started_at': started,
        'finished_at': _utc_now(),
        'exit_code': int(result.returncode),
        'command': list(command),
        'stdout': _truncate(result.stdout or ''),
        'stderr': _truncate(result.stderr or ''),
    }
    _append_jsonl(report_path, row)
    emit_line('Job {0} exit_code={1}'.format(name, row['exit_code']))
    return row


def _health_allows_run(health: Dict[str, object]) -> bool:
    """Return True when circuit breaker allows job execution."""
    open_until = health.get('circuit_open_until')
    if not isinstance(open_until, str) or not open_until:
        return True
    when = _parse_utc(open_until)
    if when is None:
        return True
    return datetime.now(timezone.utc) >= when


def _update_health(*, health: Dict[str, object], result: Dict[str, object]) -> None:
    """Update in-memory circuit breaker from one job result."""
    exit_code = int(result.get('exit_code', 0))
    status = str(result.get('status') or '')
    max_failures = int(health.get('max_consecutive_failures', 1))
    cooldown_minutes = int(health.get('cooldown_minutes', 1))
    now = datetime.now(timezone.utc)

    if status == 'skipped_circuit_open':
        return
    if exit_code == 0:
        health['consecutive_failures'] = 0
        health['circuit_open_until'] = None
        return
    consecutive = int(health.get('consecutive_failures', 0)) + 1
    health['consecutive_failures'] = consecutive
    health['last_failure_at'] = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    health['last_failure_job'] = str(result.get('name') or '')
    if consecutive < max_failures:
        return
    reopen_at = now + timedelta(minutes=cooldown_minutes)
    health['circuit_open_until'] = reopen_at.strftime('%Y-%m-%dT%H:%M:%SZ')
    emit_line(
        'Circuit opened after {0} consecutive failures; cooldown until {1}.'.format(
            consecutive,
            health['circuit_open_until'],
        )
    )


def _load_apscheduler() -> Tuple[Optional[Callable], Optional[Callable], Optional[str]]:
    """Lazily import APScheduler classes."""
    try:
        from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
        from apscheduler.schedulers.blocking import BlockingScheduler
    except Exception as exc:  # pragma: no cover - import error branch
        return None, None, str(exc)
    return BlockingScheduler, SQLAlchemyJobStore, None


def _acquire_lock(
    lock_path: Path,
    *,
    stale_after_seconds: int = 0,
    runtime_scope: str = '',
) -> Optional[int]:
    """Acquire process lock by creating lock file atomically."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    normalized_runtime_scope = _normalize_runtime_scope(runtime_scope)
    try:
        fd = os.open(str(lock_path), flags)
    except FileExistsError:
        if _reap_stale_lock(
            lock_path,
            stale_after_seconds=stale_after_seconds,
            runtime_scope=normalized_runtime_scope,
        ):
            try:
                fd = os.open(str(lock_path), flags)
            except FileExistsError:
                return None
        else:
            return None
    payload = {
        'pid': os.getpid(),
        'acquired_at': _utc_now(),
    }
    if normalized_runtime_scope:
        payload['runtime_scope'] = normalized_runtime_scope
    serialized = json.dumps(payload, ensure_ascii=True) + '\n'
    os.write(fd, serialized.encode('utf-8'))
    return fd


def _release_lock(lock_path: Path, fd: int) -> None:
    """Release process lock."""
    with suppress(OSError):
        os.close(fd)
    with suppress(OSError):
        lock_path.unlink()


def _reap_stale_lock(lock_path: Path, *, stale_after_seconds: int, runtime_scope: str) -> bool:
    """Reap stale lock when owner PID is gone and lock age exceeds threshold."""
    payload = _read_lock_payload(lock_path)
    owner_runtime_scope = _normalize_runtime_scope(payload.get('runtime_scope'))
    current_runtime_scope = _normalize_runtime_scope(runtime_scope)
    if (
        owner_runtime_scope
        and current_runtime_scope
        and owner_runtime_scope != current_runtime_scope
    ):
        emit_line(
            'Detected foreign scheduler lock scope; skip stale reap: owner={0} current={1}'.format(
                owner_runtime_scope,
                current_runtime_scope,
            )
        )
        return False
    pid = _int_value(payload.get('pid'))
    acquired_at = _parse_utc(str(payload.get('acquired_at') or ''))
    now = datetime.now(timezone.utc)
    age_seconds = None
    if acquired_at is not None:
        age_seconds = max(0, int((now - acquired_at).total_seconds()))
    if pid is not None and int(pid) == int(os.getpid()):
        with suppress(OSError):
            lock_path.unlink()
        emit_line('Reaped stale scheduler lock from PID reuse: {0}'.format(lock_path))
        return True

    pid_alive = pid is not None and _pid_is_alive(pid)
    if pid_alive and pid is not None and not _pid_matches_scheduler_process(pid):
        with suppress(OSError):
            lock_path.unlink()
        emit_line(
            'Reaped stale scheduler lock held by non-scheduler process: pid={0} path={1}'.format(
                pid,
                lock_path,
            )
        )
        return True

    pid_dead = pid is not None and not pid_alive
    age_stale = age_seconds is None or age_seconds >= max(0, int(stale_after_seconds))
    if not pid_dead:
        return False
    if int(stale_after_seconds) > 0 and not age_stale:
        return False
    with suppress(OSError):
        lock_path.unlink()
    emit_line('Reaped stale scheduler lock: {0}'.format(lock_path))
    return True


def _read_lock_payload(lock_path: Path) -> Dict[str, object]:
    """Read lock payload JSON best-effort."""
    if not lock_path.exists():
        return {}
    try:
        raw = lock_path.read_text(encoding='utf-8', errors='replace').strip()
    except OSError:
        return {}
    if not raw:
        return {}
    try:
        payload = json.loads(raw)
    except ValueError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _pid_is_alive(pid: int) -> bool:
    """Return True when PID appears alive."""
    return _process_pid_is_alive(pid)


def _pid_matches_scheduler_process(pid: int) -> bool:
    """Return True when PID command line appears to be this scheduler process."""
    command_line = _read_pid_command_line(pid).strip().lower()
    if not command_line:
        return True
    module_flag = '-m scripts.maintenance.run_local_scheduler'
    path_posix = 'scripts/maintenance/run_local_scheduler.py'
    path_windows = 'scripts\\maintenance\\run_local_scheduler.py'
    return module_flag in command_line or path_posix in command_line or path_windows in command_line


def _read_pid_command_line(pid: int) -> str:
    """Read process command line in a cross-platform best-effort way."""
    if pid <= 0:
        return ''
    if os.name == 'nt':
        return _read_pid_command_line_windows(pid)
    return _read_pid_command_line_posix(pid)


def _read_pid_command_line_posix(pid: int) -> str:
    """Read process command line for POSIX hosts."""
    proc_cmdline = Path('/proc/{0}/cmdline'.format(pid))
    if proc_cmdline.exists():
        try:
            raw = proc_cmdline.read_bytes()
        except OSError:
            raw = b''
        if raw:
            return raw.replace(b'\x00', b' ').decode('utf-8', errors='replace').strip()
    result = subprocess.run(  # noqa: S603
        ['ps', '-p', str(pid), '-o', 'args='],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return ''
    return str(result.stdout or '').strip()


def _read_pid_command_line_windows(pid: int) -> str:
    """Read process command line for Windows hosts."""
    command = (
        '[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;'
        '$p=Get-CimInstance Win32_Process -Filter "ProcessId={0}";'
        'if ($null -eq $p) {{ "" }} else {{ $p.CommandLine }}'
    ).format(int(pid))
    result = subprocess.run(  # noqa: S603
        ['powershell', '-NoProfile', '-Command', command],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return ''
    return str(result.stdout or '').strip()


def _clear_stop_signal(path: Path) -> None:
    """Clear stop signal file when present."""
    with suppress(OSError):
        path.unlink()


def _int_value(raw: object) -> Optional[int]:
    """Convert value to int when possible."""
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def _normalize_runtime_scope(raw: object) -> str:
    """Normalize runtime-scope marker for cross-runtime lock safety."""
    text = str(raw or '').strip().lower()
    if not text:
        return ''
    return ''.join(
        char for char in text if char.isascii() and (char.isalnum() or char in {'-', '_'})
    )


def _runtime_scope() -> str:
    """Return current runtime scope used for lock ownership tagging."""
    scope = _normalize_runtime_scope(
        os.environ.get('DI_EFFECT_RUNTIME_SCOPE')
        or os.environ.get('AUTONOMY_RUNTIME_SCOPE')
        or 'host'
    )
    return scope or 'host'


def _write_heartbeat(path: Path, payload: Dict[str, object]) -> None:
    """Write heartbeat JSON atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _write_state_file(path: Path, payload: Dict[str, object]) -> None:
    """Write scheduler state JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _append_jsonl(path: Path, payload: Dict[str, object]) -> None:
    """Append one JSON row to JSONL report."""
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(payload, ensure_ascii=True) + '\n'
    with path.open('a', encoding='utf-8') as handle:
        handle.write(line)


def _resolve_path(root: Path, value: str) -> Path:
    """Resolve absolute or repo-relative path."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _truncate(text: str, *, limit: int = 3000) -> str:
    """Truncate long text for scheduler reports."""
    if len(text) <= limit:
        return text
    return text[:limit] + '\n...[truncated]...'


def _utc_now() -> str:
    """Return ISO UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _parse_utc(value: str) -> Optional[datetime]:
    """Parse UTC timestamp in ISO form."""
    text = str(value).strip()
    if not text:
        return None
    try:
        if text.endswith('Z'):
            return datetime.strptime(text, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

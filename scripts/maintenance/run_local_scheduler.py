"""Run a cross-platform local scheduler for unattended single-agent autonomy."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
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
    lock_path='var/tools/autonomy/locks/local_scheduler.lock',
    heartbeat_path='var/artifacts/autonomy/heartbeat.json',
    scheduler_report_path='var/artifacts/autonomy/scheduler_runs.jsonl',
    scheduler_state_path='var/artifacts/autonomy/scheduler_state.json',
    jobstore_path='var/tools/autonomy/scheduler/jobs.sqlite',
    cycle_command_module='scripts.maintenance.run_single_agent_orchestrator',
)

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
    lock_path: str = typer.Option(
        _DEFAULTS.lock_path,
        '--lock-path',
        help='Process lock file path.',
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
        lock_path=lock_path,
        heartbeat_path=heartbeat_path,
        scheduler_report_path=scheduler_report_path,
        scheduler_state_path=scheduler_state_path,
        jobstore_path=jobstore_path,
        cycle_command_module=cycle_command_module,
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
    lock_path = _resolve_path(root, args.lock_path)
    heartbeat_path = _resolve_path(root, args.heartbeat_path)
    report_path = _resolve_path(root, args.scheduler_report_path)
    state_path = _resolve_path(root, args.scheduler_state_path)
    jobstore_path = _resolve_path(root, args.jobstore_path)

    lock_fd = _acquire_lock(lock_path)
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
            },
        )
        if bool(args.once):
            return _run_cycle_once(
                root=root,
                args=args,
                report_path=report_path,
                heartbeat_path=heartbeat_path,
            )
        return _run_scheduler_loop(
            root=root,
            args=args,
            heartbeat_path=heartbeat_path,
            report_path=report_path,
            state_path=state_path,
            jobstore_path=jobstore_path,
        )
    finally:
        _release_lock(lock_path, lock_fd)


def _run_cycle_once(
    *,
    root: Path,
    args: SimpleNamespace,
    report_path: Path,
    heartbeat_path: Path,
) -> int:
    """Run exactly one autonomy cycle without APScheduler."""
    cycle_command = _build_cycle_command(args)
    result = _run_job_command(
        root=root,
        name='single_agent_cycle_once',
        command=cycle_command,
        report_path=report_path,
    )
    _write_heartbeat(
        heartbeat_path,
        {
            'status': 'once_complete',
            'updated_at': _utc_now(),
            'last_job': result,
            'pid': os.getpid(),
        },
    )
    return int(result.get('exit_code', 1))


def _run_scheduler_loop(  # noqa: PLR0913
    *,
    root: Path,
    args: SimpleNamespace,
    heartbeat_path: Path,
    report_path: Path,
    state_path: Path,
    jobstore_path: Path,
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

    def _guarded_run(*, name: str, command: Sequence[str]) -> Dict[str, object]:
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
        result = _run_job_command(root=root, name=name, command=command, report_path=report_path)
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

    def _cycle_job() -> None:
        result = _guarded_run(name='single_agent_cycle', command=_build_cycle_command(args))
        _write_heartbeat(
            heartbeat_path,
            {
                'status': 'running',
                'updated_at': _utc_now(),
                'last_job': result,
                'health': dict(health),
                'pid': os.getpid(),
            },
        )

    scheduler.add_job(
        _cycle_job,
        trigger='interval',
        minutes=int(args.interval_minutes),
        id='single_agent_cycle',
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=max(30, int(args.heartbeat_seconds) * 2),
    )

    if bool(args.enable_dirty_poll):

        def _poll_job() -> None:
            _guarded_run(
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

        scheduler.add_job(
            _poll_job,
            trigger='interval',
            minutes=int(args.dirty_poll_minutes),
            id='dirty_poll',
            replace_existing=True,
            max_instances=1,
            coalesce=True,
            misfire_grace_time=max(30, int(args.heartbeat_seconds) * 2),
        )

    if bool(args.enable_learning):

        def _learning_job() -> None:
            _guarded_run(
                name='learning_tune',
                command=[
                    sys.executable,
                    '-m',
                    'scripts.maintenance.tune_skill_opportunity_weights',
                    '--profile',
                    'unattended',
                ],
            )
            _guarded_run(
                name='learning_ingest',
                command=[
                    sys.executable,
                    '-m',
                    'scripts.maintenance.ingest_external_knowledge',
                ],
            )
            _guarded_run(
                name='learning_memory_maintenance',
                command=[
                    sys.executable,
                    '-m',
                    'scripts.maintenance.maintain_autonomy_memory',
                ],
            )

        scheduler.add_job(
            _learning_job,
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
            'jobs': ['single_agent_cycle']
            + (['dirty_poll'] if bool(args.enable_dirty_poll) else [])
            + (['learning_tune'] if bool(args.enable_learning) else []),
            'status': 'running',
            'health': dict(health),
            'pid': os.getpid(),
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
        },
    )
    emit_line('Local scheduler started. Press Ctrl+C to stop.')
    try:
        scheduler.start()
    except KeyboardInterrupt:
        emit_line('Local scheduler interrupted by user.')
    finally:
        _write_state_file(
            state_path,
            {
                'updated_at': _utc_now(),
                'status': 'stopped',
                'pid': os.getpid(),
            },
        )
        _write_heartbeat(
            heartbeat_path,
            {
                'status': 'stopped',
                'updated_at': _utc_now(),
                'pid': os.getpid(),
            },
        )
    return 0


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


def _acquire_lock(lock_path: Path) -> Optional[int]:
    """Acquire process lock by creating lock file atomically."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    try:
        fd = os.open(str(lock_path), flags)
    except FileExistsError:
        return None
    payload = json.dumps({'pid': os.getpid(), 'acquired_at': _utc_now()}, ensure_ascii=True) + '\n'
    os.write(fd, payload.encode('utf-8'))
    return fd


def _release_lock(lock_path: Path, fd: int) -> None:
    """Release process lock."""
    with suppress(OSError):
        os.close(fd)
    with suppress(OSError):
        lock_path.unlink()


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

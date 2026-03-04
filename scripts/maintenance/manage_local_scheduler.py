"""Manage local scheduler lifecycle with explicit start/stop/status controls."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import shlex
import signal
import subprocess
import sys
import time
from contextlib import suppress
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
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
VALID_ACTIONS = {'start', 'stop', 'status', 'restart'}
_DEFAULTS = SimpleNamespace(
    action='status',
    scheduler_module='scripts.maintenance.run_local_scheduler',
    scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
    python_executable=sys.executable,
    lock_path='var/tools/autonomy/locks/local_scheduler.lock',
    stop_signal_path='var/tools/autonomy/locks/local_scheduler.stop',
    heartbeat_path='var/artifacts/autonomy/heartbeat.json',
    state_path='var/artifacts/autonomy/scheduler_state.json',
    stdout_log_path='var/tools/autonomy/logs/local_scheduler.stdout.log',
    stderr_log_path='var/tools/autonomy/logs/local_scheduler.stderr.log',
    report_path='var/artifacts/autonomy/local_scheduler_manager.json',
    start_timeout_seconds=20,
    graceful_timeout_seconds=25,
    max_heartbeat_age_seconds=300,
    force=True,
    require_running=False,
    require_healthy=False,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage local scheduler process lifecycle.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    action: str = typer.Argument(
        _DEFAULTS.action,
        help='Lifecycle action: start, stop, status, restart.',
    ),
    scheduler_module: str = typer.Option(
        _DEFAULTS.scheduler_module,
        '--scheduler-module',
        help='Module path used when spawning local scheduler.',
    ),
    scheduler_args: str = typer.Option(
        _DEFAULTS.scheduler_args,
        '--scheduler-args',
        help='Arguments forwarded when spawning scheduler.',
    ),
    python_executable: str = typer.Option(
        _DEFAULTS.python_executable,
        '--python-executable',
        help='Python executable used to spawn scheduler.',
    ),
    lock_path: str = typer.Option(
        _DEFAULTS.lock_path,
        '--lock-path',
        help='Scheduler lock file path.',
    ),
    stop_signal_path: str = typer.Option(
        _DEFAULTS.stop_signal_path,
        '--stop-signal-path',
        help='Stop-signal file path consumed by local scheduler.',
    ),
    heartbeat_path: str = typer.Option(
        _DEFAULTS.heartbeat_path,
        '--heartbeat-path',
        help='Scheduler heartbeat file path.',
    ),
    state_path: str = typer.Option(
        _DEFAULTS.state_path,
        '--state-path',
        help='Scheduler state file path.',
    ),
    stdout_log_path: str = typer.Option(
        _DEFAULTS.stdout_log_path,
        '--stdout-log-path',
        help='Stdout log path for spawned scheduler process.',
    ),
    stderr_log_path: str = typer.Option(
        _DEFAULTS.stderr_log_path,
        '--stderr-log-path',
        help='Stderr log path for spawned scheduler process.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Lifecycle report JSON path.',
    ),
    start_timeout_seconds: int = typer.Option(
        _DEFAULTS.start_timeout_seconds,
        '--start-timeout-seconds',
        min=1,
        help='Max wait time for lock/heartbeat after start.',
    ),
    graceful_timeout_seconds: int = typer.Option(
        _DEFAULTS.graceful_timeout_seconds,
        '--graceful-timeout-seconds',
        min=1,
        help='Wait time for graceful stop before force-kill path.',
    ),
    max_heartbeat_age_seconds: int = typer.Option(
        _DEFAULTS.max_heartbeat_age_seconds,
        '--max-heartbeat-age-seconds',
        min=1,
        help='Heartbeat age threshold used for status health.',
    ),
    force: bool = typer.Option(
        _DEFAULTS.force,
        '--force/--no-force',
        help='Force-kill scheduler process when graceful stop times out.',
    ),
    require_running: bool = typer.Option(
        _DEFAULTS.require_running,
        '--require-running',
        help='Status mode exits non-zero when scheduler is not running.',
    ),
    require_healthy: bool = typer.Option(
        _DEFAULTS.require_healthy,
        '--require-healthy',
        help='Status mode exits non-zero when scheduler heartbeat is stale.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Execute lifecycle management action."""
    args = SimpleNamespace(
        action=action,
        scheduler_module=scheduler_module,
        scheduler_args=scheduler_args,
        python_executable=python_executable,
        lock_path=lock_path,
        stop_signal_path=stop_signal_path,
        heartbeat_path=heartbeat_path,
        state_path=state_path,
        stdout_log_path=stdout_log_path,
        stderr_log_path=stderr_log_path,
        report_path=report_path,
        start_timeout_seconds=start_timeout_seconds,
        graceful_timeout_seconds=graceful_timeout_seconds,
        max_heartbeat_age_seconds=max_heartbeat_age_seconds,
        force=force,
        require_running=require_running,
        require_healthy=require_healthy,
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
    """Run lifecycle action."""
    action = str(args.action).strip().lower()
    if action not in VALID_ACTIONS:
        raise typer.BadParameter('action must be one of: start, stop, status, restart')

    root = repo_root()
    lock_path = _resolve_path(root, str(args.lock_path))
    stop_signal_path = _resolve_path(root, str(args.stop_signal_path))
    heartbeat_path = _resolve_path(root, str(args.heartbeat_path))
    state_path = _resolve_path(root, str(args.state_path))
    stdout_log_path = _resolve_path(root, str(args.stdout_log_path))
    stderr_log_path = _resolve_path(root, str(args.stderr_log_path))
    report_path = _resolve_path(root, str(args.report_path))

    if action == 'start':
        code = _action_start(
            root=root,
            lock_path=lock_path,
            stop_signal_path=stop_signal_path,
            stdout_log_path=stdout_log_path,
            stderr_log_path=stderr_log_path,
            python_executable=str(args.python_executable),
            scheduler_module=str(args.scheduler_module),
            scheduler_args=str(args.scheduler_args),
            start_timeout_seconds=int(args.start_timeout_seconds),
        )
    elif action == 'stop':
        code = _action_stop(
            root=root,
            lock_path=lock_path,
            stop_signal_path=stop_signal_path,
            graceful_timeout_seconds=int(args.graceful_timeout_seconds),
            force=bool(args.force),
        )
    elif action == 'restart':
        stop_code = _action_stop(
            root=root,
            lock_path=lock_path,
            stop_signal_path=stop_signal_path,
            graceful_timeout_seconds=int(args.graceful_timeout_seconds),
            force=bool(args.force),
        )
        if stop_code != 0:
            _write_report(
                report_path,
                {
                    'generated_at': _utc_now(),
                    'action': action,
                    'ok': False,
                    'details': 'restart failed during stop phase',
                },
            )
            return stop_code
        code = _action_start(
            root=root,
            lock_path=lock_path,
            stop_signal_path=stop_signal_path,
            stdout_log_path=stdout_log_path,
            stderr_log_path=stderr_log_path,
            python_executable=str(args.python_executable),
            scheduler_module=str(args.scheduler_module),
            scheduler_args=str(args.scheduler_args),
            start_timeout_seconds=int(args.start_timeout_seconds),
        )
    else:
        status = _collect_status(
            lock_path=lock_path,
            stop_signal_path=stop_signal_path,
            heartbeat_path=heartbeat_path,
            state_path=state_path,
            max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds),
        )
        _write_report(
            report_path,
            {
                'generated_at': _utc_now(),
                'action': action,
                'ok': bool(status.get('running')) and not bool(status.get('heartbeat_stale')),
                'status': status,
            },
        )
        emit_line(
            'Local scheduler status: running={0} healthy={1} pid={2}'.format(
                status.get('running'),
                status.get('healthy'),
                status.get('lock_pid'),
            )
        )
        if bool(args.require_running) and not bool(status.get('running')):
            return 1
        if bool(args.require_healthy) and not bool(status.get('healthy')):
            return 2
        return 0

    status = _collect_status(
        lock_path=lock_path,
        stop_signal_path=stop_signal_path,
        heartbeat_path=heartbeat_path,
        state_path=state_path,
        max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds),
    )
    _write_report(
        report_path,
        {
            'generated_at': _utc_now(),
            'action': action,
            'ok': code == 0,
            'exit_code': code,
            'status': status,
        },
    )
    return code


def _action_start(  # noqa: PLR0913
    *,
    root: Path,
    lock_path: Path,
    stop_signal_path: Path,
    stdout_log_path: Path,
    stderr_log_path: Path,
    python_executable: str,
    scheduler_module: str,
    scheduler_args: str,
    start_timeout_seconds: int,
) -> int:
    """Start scheduler process when not already running."""
    current_pid = _scheduler_pid(lock_path)
    if current_pid is not None and _pid_is_alive(current_pid):
        emit_line('Local scheduler already running: pid={0}'.format(current_pid))
        return 0
    _remove_stale_lock(lock_path)
    _clear_stop_signal(stop_signal_path)

    command = _build_scheduler_command(
        python_executable=python_executable,
        scheduler_module=scheduler_module,
        scheduler_args=scheduler_args,
    )
    spawned_pid = _spawn_detached(
        command=command,
        cwd=root,
        stdout_log_path=stdout_log_path,
        stderr_log_path=stderr_log_path,
    )
    ok = _wait_for_running(
        lock_path=lock_path,
        spawned_pid=spawned_pid,
        timeout_seconds=start_timeout_seconds,
    )
    if ok:
        emit_line('Local scheduler started: pid={0}'.format(_scheduler_pid(lock_path) or spawned_pid))
        return 0
    emit_line('Local scheduler did not become ready within timeout.')
    return 1


def _action_stop(
    *,
    root: Path,
    lock_path: Path,
    stop_signal_path: Path,
    graceful_timeout_seconds: int,
    force: bool,
) -> int:
    """Request scheduler stop and optionally force-kill when needed."""
    pid = _scheduler_pid(lock_path)
    if pid is None or not _pid_is_alive(pid):
        _remove_stale_lock(lock_path)
        _clear_stop_signal(stop_signal_path)
        emit_line('Local scheduler is not running.')
        return 0
    _write_stop_signal(stop_signal_path, pid=pid)
    stopped = _wait_for_pid_exit(pid, timeout_seconds=graceful_timeout_seconds)
    if not stopped and force:
        _force_terminate_pid(root=root, pid=pid)
        stopped = _wait_for_pid_exit(pid, timeout_seconds=5)
    if stopped:
        _remove_stale_lock(lock_path)
        _clear_stop_signal(stop_signal_path)
        emit_line('Local scheduler stopped: pid={0}'.format(pid))
        return 0
    emit_line('Local scheduler stop timed out: pid={0}'.format(pid))
    return 1


def _collect_status(  # noqa: PLR0913
    *,
    lock_path: Path,
    stop_signal_path: Path,
    heartbeat_path: Path,
    state_path: Path,
    max_heartbeat_age_seconds: int,
) -> Dict[str, object]:
    """Collect scheduler process/heartbeat status."""
    lock_payload = _read_json(lock_path)
    state_payload = _read_json(state_path)
    heartbeat_payload = _read_json(heartbeat_path)
    lock_pid = _int_value(lock_payload.get('pid'))
    running = lock_pid is not None and _pid_is_alive(lock_pid)

    heartbeat_age_seconds = None
    heartbeat_updated_at = str(heartbeat_payload.get('updated_at') or '')
    heartbeat_dt = _parse_utc(heartbeat_updated_at)
    if heartbeat_dt is not None:
        heartbeat_age_seconds = int((datetime.now(timezone.utc) - heartbeat_dt).total_seconds())
    heartbeat_stale = False
    if heartbeat_age_seconds is not None:
        heartbeat_stale = heartbeat_age_seconds > max(1, int(max_heartbeat_age_seconds))

    return {
        'lock_path': str(lock_path),
        'lock_exists': lock_path.exists(),
        'lock_pid': lock_pid,
        'running': running,
        'stop_signal_path': str(stop_signal_path),
        'stop_signal_exists': stop_signal_path.exists(),
        'heartbeat_path': str(heartbeat_path),
        'heartbeat_updated_at': heartbeat_updated_at,
        'heartbeat_age_seconds': heartbeat_age_seconds,
        'heartbeat_stale': heartbeat_stale,
        'state_path': str(state_path),
        'state_status': str(state_payload.get('status') or ''),
        'healthy': bool(running) and not bool(heartbeat_stale),
    }


def _build_scheduler_command(
    *, python_executable: str, scheduler_module: str, scheduler_args: str
) -> List[str]:
    """Build detached scheduler command."""
    command = [
        str(Path(str(python_executable).strip() or sys.executable).expanduser()),
        '-m',
        str(scheduler_module).strip(),
    ]
    command.extend(_split_cli_args(scheduler_args))
    return command


def _split_cli_args(raw: str) -> List[str]:
    """Split CLI argument string into tokens."""
    text = str(raw).strip()
    if not text:
        return []
    return shlex.split(text, posix=(os.name != 'nt'))


def _spawn_detached(
    *,
    command: Sequence[str],
    cwd: Path,
    stdout_log_path: Path,
    stderr_log_path: Path,
) -> int:
    """Spawn detached scheduler process and return PID."""
    stdout_log_path.parent.mkdir(parents=True, exist_ok=True)
    stderr_log_path.parent.mkdir(parents=True, exist_ok=True)
    with stdout_log_path.open('a', encoding='utf-8') as stdout_handle, stderr_log_path.open(
        'a', encoding='utf-8'
    ) as stderr_handle:
        kwargs: Dict[str, object] = {
            'cwd': str(cwd),
            'stdin': subprocess.DEVNULL,
            'stdout': stdout_handle,
            'stderr': stderr_handle,
            'close_fds': True,
        }
        if os.name == 'nt':
            kwargs['creationflags'] = int(
                getattr(subprocess, 'DETACHED_PROCESS', 0)
                | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
            )
        else:
            kwargs['start_new_session'] = True
        process = subprocess.Popen(list(command), **kwargs)  # noqa: S603
    return int(process.pid)


def _write_stop_signal(path: Path, *, pid: int) -> None:
    """Write stop-signal marker for graceful scheduler shutdown."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'requested_at': _utc_now(),
        'requestor_pid': os.getpid(),
        'target_pid': int(pid),
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _wait_for_running(*, lock_path: Path, spawned_pid: int, timeout_seconds: int) -> bool:
    """Wait until lock holder PID appears alive."""
    deadline = time.monotonic() + max(1, int(timeout_seconds))
    while time.monotonic() < deadline:
        pid = _scheduler_pid(lock_path)
        if pid is not None and _pid_is_alive(pid):
            return True
        if not _pid_is_alive(spawned_pid):
            return False
        time.sleep(0.5)
    return False


def _wait_for_pid_exit(pid: int, *, timeout_seconds: int) -> bool:
    """Wait until PID exits."""
    deadline = time.monotonic() + max(1, int(timeout_seconds))
    while time.monotonic() < deadline:
        if not _pid_is_alive(pid):
            return True
        time.sleep(0.5)
    return not _pid_is_alive(pid)


def _force_terminate_pid(*, root: Path, pid: int) -> None:
    """Force terminate PID (and process tree on Windows)."""
    if pid <= 0:
        return
    if os.name == 'nt':
        run_command(
            ['taskkill', '/PID', str(pid), '/T', '/F'],
            cwd=root,
            capture_output=True,
            check=False,
        )
        return
    with suppress(OSError):
        os.kill(pid, signal.SIGTERM)
    if _wait_for_pid_exit(pid, timeout_seconds=2):
        return
    with suppress(OSError):
        os.kill(pid, signal.SIGKILL)


def _scheduler_pid(lock_path: Path) -> Optional[int]:
    """Read scheduler lock PID."""
    payload = _read_json(lock_path)
    return _int_value(payload.get('pid'))


def _remove_stale_lock(lock_path: Path) -> None:
    """Remove lock file when owner PID is not alive."""
    pid = _scheduler_pid(lock_path)
    if pid is not None and _pid_is_alive(pid):
        return
    with suppress(OSError):
        lock_path.unlink()


def _clear_stop_signal(path: Path) -> None:
    """Clear stop signal file."""
    with suppress(OSError):
        path.unlink()


def _read_json(path: Path) -> Dict[str, object]:
    """Read JSON payload best-effort."""
    if not path.exists():
        return {}
    try:
        text = path.read_text(encoding='utf-8', errors='replace').strip()
    except OSError:
        return {}
    if not text:
        return {}
    try:
        payload = json.loads(text)
    except ValueError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _pid_is_alive(pid: int) -> bool:
    """Return True when PID appears alive."""
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _resolve_path(root: Path, value: str) -> Path:
    """Resolve absolute or repo-relative path."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _int_value(raw: object) -> Optional[int]:
    """Convert raw value to int when possible."""
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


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


def _write_report(path: Path, payload: Dict[str, object]) -> None:
    """Write lifecycle report JSON."""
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

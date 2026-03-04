"""Manage legacy Windows Task Scheduler entries for migration and cleanup."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from subprocess import CompletedProcess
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
# Types and Constants
# ============================================================================

TIME_RE = re.compile(r'^(?P<hour>\d{2}):(?P<minute>\d{2})$')
WEEKDAY_MAP = {
    'MON': 'MON',
    'TUE': 'TUE',
    'WED': 'WED',
    'THU': 'THU',
    'FRI': 'FRI',
    'SAT': 'SAT',
    'SUN': 'SUN',
}
SUPPORTED_MODES = ('plan', 'check', 'apply', 'remove')

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

TASK_PREFIX_DEFAULT = 'di-effect-autonomous'
DAILY_TIME_DEFAULT = '09:00'
WEEKLY_DAY_DEFAULT = 'SUN'
WEEKLY_TIME_DEFAULT = '10:00'
INCLUDE_POLL_DEFAULT = False
POLL_EVERY_MINUTES_DEFAULT = 15
POLL_START_TIME_DEFAULT = '00:00'
POLL_PROFILE_DEFAULT = 'daily'
POLL_COMMIT_RETRIES_DEFAULT = 2
POLL_NO_VERIFY_FALLBACK_DEFAULT = True
POLL_CONTINUE_ON_FAILURE_DEFAULT = True
LOG_DIR_DEFAULT = Path('var/tools/autonomous/logs')
WRAPPER_DIR_DEFAULT = Path('var/tools/autonomous/tasks')
REPORT_JSON_DEFAULT = Path('var/artifacts/maintenance/autonomous_schedule.json')
ALLOW_LEGACY_APPLY_DEFAULT = False

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Manage legacy Windows Task Scheduler entries for migration and cleanup.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    apply: bool = typer.Option(
        False,
        '--apply',
        help='Create or update scheduled tasks.',
    ),
    check: bool = typer.Option(
        False,
        '--check',
        help='Check whether scheduled tasks exist.',
    ),
    remove: bool = typer.Option(
        False,
        '--remove',
        help='Delete scheduled tasks.',
    ),
    task_prefix: str = typer.Option(
        TASK_PREFIX_DEFAULT,
        '--task-prefix',
        help='Task name prefix.',
    ),
    daily_time: str = typer.Option(
        DAILY_TIME_DEFAULT,
        '--daily-time',
        help='Daily trigger time in HH:MM (24h).',
    ),
    weekly_day: str = typer.Option(
        WEEKLY_DAY_DEFAULT,
        '--weekly-day',
        help='Weekly trigger day: MON..SUN.',
    ),
    weekly_time: str = typer.Option(
        WEEKLY_TIME_DEFAULT,
        '--weekly-time',
        help='Weekly trigger time in HH:MM (24h).',
    ),
    include_poll: bool = typer.Option(
        INCLUDE_POLL_DEFAULT,
        '--include-poll',
        help='Include a minute-based polling task that triggers autonomous commit only when dirty.',
    ),
    poll_every_minutes: int = typer.Option(
        POLL_EVERY_MINUTES_DEFAULT,
        '--poll-every-minutes',
        min=1,
        help='Polling task interval in minutes.',
    ),
    poll_start_time: str = typer.Option(
        POLL_START_TIME_DEFAULT,
        '--poll-start-time',
        help='Polling task start time in HH:MM (24h).',
    ),
    poll_profile: str = typer.Option(
        POLL_PROFILE_DEFAULT,
        '--poll-profile',
        help='Polling task autonomous profile: daily, weekly, or full.',
    ),
    poll_commit_retries: int = typer.Option(
        POLL_COMMIT_RETRIES_DEFAULT,
        '--poll-commit-retries',
        min=0,
        help='Commit retries forwarded to run_autonomous_if_dirty.',
    ),
    poll_no_verify_fallback: bool = typer.Option(
        POLL_NO_VERIFY_FALLBACK_DEFAULT,
        '--poll-no-verify-fallback/--no-poll-no-verify-fallback',
        help='Forward no-verify fallback behavior to run_autonomous_if_dirty.',
    ),
    poll_continue_on_failure: bool = typer.Option(
        POLL_CONTINUE_ON_FAILURE_DEFAULT,
        '--poll-continue-on-failure/--poll-stop-on-failure',
        help='Forward continue-on-failure behavior to run_autonomous_if_dirty.',
    ),
    python_executable: str = typer.Option(
        sys.executable,
        '--python-executable',
        help='Python executable used by scheduled tasks.',
    ),
    log_dir: str = typer.Option(
        str(LOG_DIR_DEFAULT),
        '--log-dir',
        help='Directory for scheduled task logs.',
    ),
    wrapper_dir: str = typer.Option(
        str(WRAPPER_DIR_DEFAULT),
        '--wrapper-dir',
        help='Directory for generated .cmd wrappers used by Task Scheduler.',
    ),
    report_json: str = typer.Option(
        str(REPORT_JSON_DEFAULT),
        '--report-json',
        help='Output machine-readable report path.',
    ),
    allow_legacy_apply: bool = typer.Option(
        ALLOW_LEGACY_APPLY_DEFAULT,
        '--allow-legacy-apply',
        help='Allow legacy task creation/update (disabled by default; use Docker runtime instead).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the scheduler manager."""
    args = SimpleNamespace(
        apply=apply,
        check=check,
        remove=remove,
        task_prefix=task_prefix,
        daily_time=daily_time,
        weekly_day=weekly_day,
        weekly_time=weekly_time,
        include_poll=include_poll,
        poll_every_minutes=poll_every_minutes,
        poll_start_time=poll_start_time,
        poll_profile=poll_profile,
        poll_commit_retries=poll_commit_retries,
        poll_no_verify_fallback=poll_no_verify_fallback,
        poll_continue_on_failure=poll_continue_on_failure,
        python_executable=python_executable,
        log_dir=log_dir,
        wrapper_dir=wrapper_dir,
        report_json=report_json,
        allow_legacy_apply=allow_legacy_apply,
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
    """Execute scheduling flow."""
    root = repo_root()
    mode = _resolve_mode(args)
    if not _is_windows():
        emit_line('Windows Task Scheduler management is only supported on Windows.')
        return 1

    daily_time = _normalize_time(args.daily_time, option='daily-time')
    weekly_time = _normalize_time(args.weekly_time, option='weekly-time')
    weekly_day = _normalize_weekday(args.weekly_day, option='weekly-day')
    poll_start_time = _normalize_time(args.poll_start_time, option='poll-start-time')
    poll_profile = _normalize_profile(args.poll_profile, option='poll-profile')

    tasks = _build_tasks(
        prefix=args.task_prefix.strip(),
        daily_time=daily_time,
        weekly_day=weekly_day,
        weekly_time=weekly_time,
        include_poll=bool(args.include_poll),
        poll_every_minutes=int(args.poll_every_minutes),
        poll_start_time=poll_start_time,
        poll_profile=poll_profile,
        poll_commit_retries=int(args.poll_commit_retries),
        poll_no_verify_fallback=bool(args.poll_no_verify_fallback),
        poll_continue_on_failure=bool(args.poll_continue_on_failure),
    )
    python_path = _normalize_python_executable(args.python_executable)
    log_root = (root / args.log_dir).resolve()
    wrapper_root = (root / args.wrapper_dir).resolve()

    if mode == 'plan':
        records = _plan_records(tasks=tasks, wrapper_root=wrapper_root)
    elif mode == 'check':
        records = _check_tasks(tasks)
    elif mode == 'remove':
        records = _remove_tasks(tasks)
    elif not bool(getattr(args, 'allow_legacy_apply', False)):
        records = [
            {
                'task': '*',
                'action': 'apply_blocked',
                'exit_code': 1,
                'reason': 'legacy_apply_disabled_use_manage_autonomy_runtime',
            }
        ]
        emit_line(
            'Refusing legacy Task Scheduler apply. Use manage_autonomy_runtime start --runtime auto|docker.'
        )
    else:
        records = _apply_tasks(
            root=root,
            tasks=tasks,
            python_path=python_path,
            log_root=log_root,
            wrapper_root=wrapper_root,
        )

    payload = _build_report_payload(
        mode=mode,
        root=root,
        report_path=Path(args.report_json),
        python_path=python_path,
        log_root=log_root,
        wrapper_root=wrapper_root,
        tasks=tasks,
        records=records,
    )
    report_path = _write_report(root=root, report_path=Path(args.report_json), payload=payload)
    _emit_summary(mode=mode, records=records, report_path=report_path)

    failures = [item for item in records if int(item.get('exit_code', 0)) != 0]
    if mode == 'check':
        missing = [item for item in records if not bool(item.get('exists', False))]
        return 1 if missing else 0
    return 1 if failures else 0


def _is_windows() -> bool:
    """Return True on Windows."""
    return os.name == 'nt'


def _resolve_mode(args: SimpleNamespace) -> str:
    """Resolve command mode from mutually-exclusive flags."""
    enabled = [
        ('check', bool(args.check)),
        ('apply', bool(args.apply)),
        ('remove', bool(args.remove)),
    ]
    selected = [name for name, flag in enabled if flag]
    if len(selected) > 1:
        raise typer.BadParameter('Only one of --check, --apply, --remove may be set.')
    if not selected:
        return 'plan'
    return selected[0]


def _normalize_time(raw: str, *, option: str) -> str:
    """Normalize HH:MM time format."""
    value = raw.strip()
    match = TIME_RE.match(value)
    if not match:
        raise typer.BadParameter(f'--{option} must use HH:MM format.')
    hour = int(match.group('hour'))
    minute = int(match.group('minute'))
    if hour > 23 or minute > 59:
        raise typer.BadParameter(f'--{option} must be a valid 24h time.')
    return '{0:02d}:{1:02d}'.format(hour, minute)


def _normalize_weekday(raw: str, *, option: str) -> str:
    """Normalize weekly day token."""
    key = raw.strip().upper()
    value = WEEKDAY_MAP.get(key)
    if value is None:
        raise typer.BadParameter(f'--{option} must be one of {", ".join(WEEKDAY_MAP)}.')
    return value


def _normalize_python_executable(raw: str) -> str:
    """Resolve and normalize Python executable path."""
    candidate = Path(raw.strip() or sys.executable)
    return str(candidate.expanduser().resolve())


def _normalize_profile(raw: str, *, option: str) -> str:
    """Normalize autonomous profile token."""
    value = raw.strip().lower()
    if value not in {'daily', 'weekly', 'full'}:
        raise typer.BadParameter(f'--{option} must be one of daily, weekly, full.')
    return value


def _build_tasks(
    *,
    prefix: str,
    daily_time: str,
    weekly_day: str,
    weekly_time: str,
    include_poll: bool,
    poll_every_minutes: int,
    poll_start_time: str,
    poll_profile: str,
    poll_commit_retries: int,
    poll_no_verify_fallback: bool,
    poll_continue_on_failure: bool,
) -> List[Dict[str, str]]:
    """Build daily/weekly task specs."""
    task_prefix = prefix or TASK_PREFIX_DEFAULT
    tasks = [
        {
            'name': f'{task_prefix}-daily',
            'schedule': 'DAILY',
            'time': daily_time,
            'runner': 'evolve',
            'profile': 'daily',
            'evidence_tag': 'auto_daily',
        },
        {
            'name': f'{task_prefix}-weekly',
            'schedule': 'WEEKLY',
            'day': weekly_day,
            'time': weekly_time,
            'runner': 'evolve',
            'profile': 'weekly',
            'evidence_tag': 'auto_weekly',
        },
    ]
    if include_poll:
        tasks.append(
            {
                'name': f'{task_prefix}-poll',
                'schedule': 'MINUTE',
                'modifier': str(poll_every_minutes),
                'time': poll_start_time,
                'runner': 'poll',
                'profile': poll_profile,
                'evidence_tag': 'auto_poll',
                'commit_retries': str(poll_commit_retries),
                'commit_no_verify_fallback': '1' if poll_no_verify_fallback else '0',
                'continue_on_failure': '1' if poll_continue_on_failure else '0',
            }
        )
    return tasks


def _build_wrapper_path(*, wrapper_root: Path, task_name: str) -> Path:
    """Return wrapper path for one task."""
    file_name = task_name.replace(' ', '_') + '.cmd'
    return wrapper_root / file_name


def _plan_records(
    *,
    tasks: Sequence[Dict[str, str]],
    wrapper_root: Path,
) -> List[Dict[str, object]]:
    """Build dry-run records without touching Task Scheduler."""
    records: List[Dict[str, object]] = []
    for task in tasks:
        wrapper_path = _build_wrapper_path(wrapper_root=wrapper_root, task_name=task['name'])
        command = _build_create_command(task=task, wrapper_path=wrapper_path)
        records.append(
            {
                'task': task['name'],
                'action': 'plan',
                'command': command,
                'wrapper_path': str(wrapper_path),
                'exit_code': 0,
            }
        )
    return records


def _check_tasks(tasks: Sequence[Dict[str, str]]) -> List[Dict[str, object]]:
    """Check whether each task exists."""
    records: List[Dict[str, object]] = []
    for task in tasks:
        command = ['schtasks', '/Query', '/TN', task['name']]
        result = _run_schtasks(command)
        exists = int(result.returncode) == 0
        records.append(
            {
                'task': task['name'],
                'action': 'check',
                'exists': exists,
                'exit_code': int(result.returncode),
                'stdout': result.stdout or '',
                'stderr': result.stderr or '',
                'command': command,
            }
        )
    return records


def _apply_tasks(
    *,
    root: Path,
    tasks: Sequence[Dict[str, str]],
    python_path: str,
    log_root: Path,
    wrapper_root: Path,
) -> List[Dict[str, object]]:
    """Create or update tasks."""
    records: List[Dict[str, object]] = []
    wrapper_root.mkdir(parents=True, exist_ok=True)
    log_root.mkdir(parents=True, exist_ok=True)
    for task in tasks:
        wrapper_path = _write_wrapper(
            root=root,
            task=task,
            python_path=python_path,
            log_root=log_root,
            wrapper_root=wrapper_root,
        )
        command = _build_create_command(task=task, wrapper_path=wrapper_path)
        result = _run_schtasks(command)
        records.append(
            {
                'task': task['name'],
                'action': 'apply',
                'wrapper_path': str(wrapper_path),
                'exit_code': int(result.returncode),
                'stdout': result.stdout or '',
                'stderr': result.stderr or '',
                'command': command,
            }
        )
    return records


def _remove_tasks(tasks: Sequence[Dict[str, str]]) -> List[Dict[str, object]]:
    """Delete tasks."""
    records: List[Dict[str, object]] = []
    for task in tasks:
        command = ['schtasks', '/Delete', '/TN', task['name'], '/F']
        result = _run_schtasks(command)
        records.append(
            {
                'task': task['name'],
                'action': 'remove',
                'exit_code': int(result.returncode),
                'stdout': result.stdout or '',
                'stderr': result.stderr or '',
                'command': command,
            }
        )
    return records


def _build_create_command(*, task: Dict[str, str], wrapper_path: Path) -> List[str]:
    """Build one schtasks /Create command."""
    task_runner = f'"{wrapper_path.resolve()}"'
    command = [
        'schtasks',
        '/Create',
        '/TN',
        task['name'],
        '/SC',
        task['schedule'],
        '/ST',
        task['time'],
        '/TR',
        task_runner,
        '/F',
    ]
    if task['schedule'] == 'WEEKLY':
        command.extend(['/D', task['day']])
    if task['schedule'] == 'MINUTE':
        command.extend(['/MO', task['modifier']])
    return command


def _build_wrapper_payload(
    *,
    root: Path,
    python_path: str,
    task: Dict[str, str],
    log_path: Path,
) -> str:
    """Build .cmd payload used by scheduled task wrappers."""
    if task.get('runner') == 'poll':
        no_verify_flag = (
            '--commit-no-verify-fallback'
            if task.get('commit_no_verify_fallback') == '1'
            else '--no-commit-no-verify-fallback'
        )
        continue_flag = (
            '--continue-on-failure'
            if task.get('continue_on_failure') == '1'
            else '--stop-on-failure'
        )
        command_line = (
            '"{0}" -m scripts.maintenance.run_autonomous_if_dirty --once --profile {1} '
            '--commit-retries {2} --evidence-tag-prefix {3} {4} {5} >> "{6}" 2>&1'
        ).format(
            python_path,
            task['profile'],
            task.get('commit_retries', str(POLL_COMMIT_RETRIES_DEFAULT)),
            task['evidence_tag'],
            no_verify_flag,
            continue_flag,
            str(log_path.resolve()),
        )
    else:
        command_line = (
            '"{0}" -m scripts.maintenance.autonomous_evolve --profile {1} --evidence-tag {2} '
            '--fail-on-revisit >> "{3}" 2>&1'
        ).format(
            python_path,
            task['profile'],
            task['evidence_tag'],
            str(log_path.resolve()),
        )
    lines = [
        '@echo off',
        'setlocal',
        'cd /d "{0}"'.format(str(root.resolve())),
        command_line,
        'exit /b %ERRORLEVEL%',
    ]
    return '\r\n'.join(lines) + '\r\n'


def _write_wrapper(
    *,
    root: Path,
    task: Dict[str, str],
    python_path: str,
    log_root: Path,
    wrapper_root: Path,
) -> Path:
    """Write or update one scheduled-task wrapper."""
    wrapper_path = _build_wrapper_path(wrapper_root=wrapper_root, task_name=task['name'])
    payload = _build_wrapper_payload(
        root=root,
        python_path=python_path,
        task=task,
        log_path=log_root / f'{task["name"]}.log',
    )
    wrapper_path.write_text(payload, encoding='utf-8')
    return wrapper_path


def _run_schtasks(command: Sequence[str]) -> CompletedProcess:
    """Run one schtasks command."""
    return run_command(command, cwd=SCRIPT_ROOT, check=False, capture_output=True)


def _build_report_payload(
    *,
    mode: str,
    root: Path,
    report_path: Path,
    python_path: str,
    log_root: Path,
    wrapper_root: Path,
    tasks: Sequence[Dict[str, str]],
    records: Sequence[Dict[str, object]],
) -> Dict[str, object]:
    """Build machine-readable report payload."""
    resolved_report = report_path if report_path.is_absolute() else root / report_path
    failures = [item for item in records if int(item.get('exit_code', 0)) != 0]
    return {
        'generated_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'mode': mode,
        'supported_modes': list(SUPPORTED_MODES),
        'root': str(root),
        'report_path': str(resolved_report),
        'python_executable': python_path,
        'log_dir': str(log_root),
        'wrapper_dir': str(wrapper_root),
        'tasks': list(tasks),
        'records': list(records),
        'summary': {
            'total': len(records),
            'failed': len(failures),
            'status': 'ok' if not failures else 'failed',
        },
    }


def _write_report(*, root: Path, report_path: Path, payload: Dict[str, object]) -> Path:
    """Write JSON report."""
    resolved = report_path if report_path.is_absolute() else root / report_path
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
    return resolved


def _emit_summary(*, mode: str, records: Sequence[Dict[str, object]], report_path: Path) -> None:
    """Emit concise CLI summary."""
    failures = [item for item in records if int(item.get('exit_code', 0)) != 0]
    emit_line(
        'Autonomous schedule mode={0} total={1} failed={2} report={3}'.format(
            mode,
            len(records),
            len(failures),
            report_path,
        )
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

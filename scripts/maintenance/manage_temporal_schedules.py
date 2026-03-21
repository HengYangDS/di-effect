"""Manage Temporal schedules for Docker-first autonomous runtime."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import json
import sys
from datetime import datetime
from datetime import timedelta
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
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.collections import normalize_and_dedupe_strings

try:  # pragma: no cover - runtime dependency
    from temporalio.client import Client
    from temporalio.client import Schedule
    from temporalio.client import ScheduleActionStartWorkflow
    from temporalio.client import ScheduleIntervalSpec
    from temporalio.client import ScheduleOverlapPolicy
    from temporalio.client import SchedulePolicy
    from temporalio.client import ScheduleSpec
    from temporalio.client import ScheduleState
except Exception:  # pragma: no cover - runtime dependency
    Client = None
    Schedule = None
    ScheduleActionStartWorkflow = None
    ScheduleIntervalSpec = None
    ScheduleOverlapPolicy = None
    SchedulePolicy = None
    ScheduleSpec = None
    ScheduleState = None

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
KNOWN_JOB_NAMES = (
    'single-agent-cycle',
    'opportunity-discovery',
    'learning-tune',
    'learning-ingest',
    'learning-memory-maintenance',
)
UNSUPPORTED_JOB_NAMES = ('single-agent-cycle-once',)
DEFAULT_ENABLED_JOB_NAMES = (
    'single-agent-cycle',
    'opportunity-discovery',
    'learning-tune',
    'learning-ingest',
    'learning-memory-maintenance',
)
_JOB_NAME_ALIASES = {
    'single_agent_cycle': 'single-agent-cycle',
    'single_agent_cycle_once': 'single-agent-cycle-once',
    'opportunity_discovery': 'opportunity-discovery',
    'learning_tune': 'learning-tune',
    'learning_ingest': 'learning-ingest',
    'learning_memory_maintenance': 'learning-memory-maintenance',
}
VALID_ACTIONS = frozenset({'apply', 'status', 'doctor', 'remove'})

_DEFAULTS = SimpleNamespace(
    action='status',
    address='host.docker.internal:7233',
    namespace='default',
    task_queue='di-effect-command',
    workflow_name='di-effect.command',
    schedule_prefix='di-effect-autonomy',
    temporal_jobs=','.join(DEFAULT_ENABLED_JOB_NAMES + UNSUPPORTED_JOB_NAMES),
    profile='daily',
    cycle_stage='full',
    verify_mode='fast',
    cycle_executor_mode='scheduled',
    cycle_dry_run=False,
    interval_minutes=30,
    enable_learning=True,
    discovery_minutes=180,
    learning_minutes=180,
    execution_timeout_seconds=3600,
    start_timeout_seconds=10,
    overlap_policy='skip',
    catchup_window_seconds=0,
    report_path='var/artifacts/autonomy/temporal_schedules_report.json',
    require_present=True,
    require_active=True,
)
_VALID_OVERLAP_POLICIES = frozenset(
    {'skip', 'buffer_one', 'buffer_all', 'cancel_other', 'terminate_other', 'allow_all'}
)
_VALID_CYCLE_EXECUTOR_MODES = frozenset({'full', 'scheduled'})

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage Temporal schedules for autonomy runtime.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    action: str = typer.Argument(_DEFAULTS.action),
    address: str = typer.Option(_DEFAULTS.address, '--address'),
    namespace: str = typer.Option(_DEFAULTS.namespace, '--namespace'),
    task_queue: str = typer.Option(_DEFAULTS.task_queue, '--task-queue'),
    workflow_name: str = typer.Option(_DEFAULTS.workflow_name, '--workflow-name'),
    schedule_prefix: str = typer.Option(_DEFAULTS.schedule_prefix, '--schedule-prefix'),
    temporal_jobs: str = typer.Option(
        _DEFAULTS.temporal_jobs,
        '--temporal-jobs',
        help='Comma-separated job names managed as Temporal schedules.',
    ),
    profile: str = typer.Option(_DEFAULTS.profile, '--profile'),
    cycle_stage: str = typer.Option(_DEFAULTS.cycle_stage, '--cycle-stage'),
    verify_mode: str = typer.Option(_DEFAULTS.verify_mode, '--verify-mode'),
    cycle_executor_mode: str = typer.Option(
        _DEFAULTS.cycle_executor_mode,
        '--cycle-executor-mode',
        help='Executor mode for scheduled single-agent cycles: full|scheduled.',
    ),
    cycle_dry_run: bool = typer.Option(_DEFAULTS.cycle_dry_run, '--cycle-dry-run'),
    interval_minutes: int = typer.Option(
        _DEFAULTS.interval_minutes,
        '--interval-minutes',
        min=1,
    ),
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
        help=(
            'Schedule overlap policy: '
            'skip|buffer_one|buffer_all|cancel_other|terminate_other|allow_all'
        ),
    ),
    catchup_window_seconds: int = typer.Option(
        _DEFAULTS.catchup_window_seconds,
        '--catchup-window-seconds',
        min=0,
        help='Schedule catchup window. 0 means auto=min(interval, execution-timeout).',
    ),
    report_path: str = typer.Option(_DEFAULTS.report_path, '--report-path'),
    require_present: bool = typer.Option(
        _DEFAULTS.require_present,
        '--require-present/--allow-missing',
    ),
    require_active: bool = typer.Option(
        _DEFAULTS.require_active,
        '--require-active/--allow-paused',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run Temporal schedule management action."""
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
        report_path=report_path,
        require_present=require_present,
        require_active=require_active,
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
    """Execute action and write JSON report."""
    payload = _execute(args)
    report_path = resolve_repo_path(repo_root(), str(args.report_path))
    _write_json(report_path, payload)
    emit_line(
        'Temporal schedules action={0} exit_code={1} expected={2} present={3} active={4}'.format(
            payload.get('action'),
            payload.get('exit_code'),
            payload.get('summary', {}).get('expected_count', 0),
            payload.get('summary', {}).get('present_count', 0),
            payload.get('summary', {}).get('active_count', 0),
        )
    )
    return int(payload.get('exit_code', 1))


def _execute(args: SimpleNamespace) -> Dict[str, object]:
    """Execute schedule action and return payload without writing files."""
    action = str(args.action).strip().lower()
    if action not in VALID_ACTIONS:
        raise typer.BadParameter('action must be one of: apply, status, doctor, remove')

    specs, ignored_jobs = _resolve_schedule_specs(args)
    issues: List[str] = []
    errors: List[str] = []
    records: List[Dict[str, object]] = []
    extra_present: List[str] = []

    if Client is None or Schedule is None:
        issues.append('temporalio_unavailable')
        return _build_payload(
            action=action,
            args=args,
            issues=issues,
            errors=errors,
            records=records,
            extra_present=extra_present,
            ignored_jobs=ignored_jobs,
            exit_code=2,
        )

    try:
        details = _run_async(
            _execute_async(
                action=action,
                args=args,
                specs=specs,
            )
        )
    except Exception as exc:
        issues.append('temporal_connection_failed')
        errors.append(str(exc))
        return _build_payload(
            action=action,
            args=args,
            issues=issues,
            errors=errors,
            records=records,
            extra_present=extra_present,
            ignored_jobs=ignored_jobs,
            exit_code=1,
        )

    if not isinstance(details, dict):
        details = {}
    records = list(details.get('records') or [])
    extra_present = list(details.get('extra_present') or [])
    issues.extend(list(details.get('issues') or []))
    errors.extend(list(details.get('errors') or []))

    if action == 'doctor':
        if bool(args.require_present):
            missing = [row['schedule_id'] for row in records if not bool(row.get('present'))]
            if missing:
                issues.append('required_schedules_missing')
        if bool(args.require_active):
            paused = [row['schedule_id'] for row in records if bool(row.get('paused'))]
            if paused:
                issues.append('required_schedules_paused')
        if extra_present:
            issues.append('unexpected_managed_schedules_present')

    exit_code = int(details.get('exit_code', 0))
    if action == 'doctor' and issues:
        exit_code = 1
    return _build_payload(
        action=action,
        args=args,
        issues=issues,
        errors=errors,
        records=records,
        extra_present=extra_present,
        ignored_jobs=ignored_jobs,
        exit_code=exit_code,
    )


async def _execute_async(
    *,
    action: str,
    args: SimpleNamespace,
    specs: Sequence[Dict[str, object]],
) -> Dict[str, object]:
    """Execute schedule action against Temporal cluster."""
    client = await asyncio.wait_for(
        Client.connect(str(args.address).strip(), namespace=str(args.namespace).strip()),
        timeout=max(1, int(args.start_timeout_seconds)),
    )
    if action == 'apply':
        return await _apply_schedules(client=client, args=args, specs=specs)
    if action == 'remove':
        return await _remove_schedules(client=client, args=args)
    return await _status_schedules(client=client, args=args, specs=specs)


async def _apply_schedules(
    *,
    client,
    args: SimpleNamespace,
    specs: Sequence[Dict[str, object]],
) -> Dict[str, object]:
    """Create/replace managed schedules and prune unmanaged known IDs."""
    records: List[Dict[str, object]] = []
    issues: List[str] = []
    errors: List[str] = []

    desired_ids = {str(spec.get('schedule_id') or '') for spec in specs}
    for spec in specs:
        schedule_id = str(spec.get('schedule_id') or '').strip()
        if not schedule_id:
            continue
        existed = await _schedule_exists(client=client, schedule_id=schedule_id)
        if existed:
            await _delete_schedule_if_exists(client=client, schedule_id=schedule_id)
        schedule = _build_temporal_schedule(args=args, spec=spec)
        await client.create_schedule(schedule_id, schedule)
        row = await _describe_schedule(client=client, schedule_id=schedule_id)
        row['updated'] = True
        row['existed_before'] = existed
        records.append(row)

    extra_present: List[str] = []
    for schedule_id in _all_managed_schedule_ids(args):
        if schedule_id in desired_ids:
            continue
        if await _schedule_exists(client=client, schedule_id=schedule_id):
            deleted = await _delete_schedule_if_exists(client=client, schedule_id=schedule_id)
            if deleted:
                extra_present.append(schedule_id)

    if extra_present:
        issues.append('unexpected_managed_schedules_removed')
    return {
        'exit_code': 0 if not errors else 1,
        'issues': issues,
        'errors': errors,
        'records': records,
        'extra_present': sorted(extra_present),
    }


async def _remove_schedules(
    *,
    client,
    args: SimpleNamespace,
) -> Dict[str, object]:
    """Delete all managed schedules known by this module."""
    records: List[Dict[str, object]] = []
    for schedule_id in _all_managed_schedule_ids(args):
        present_before = await _schedule_exists(client=client, schedule_id=schedule_id)
        deleted = await _delete_schedule_if_exists(client=client, schedule_id=schedule_id)
        records.append(
            {
                'schedule_id': schedule_id,
                'present': present_before and not deleted,
                'deleted': deleted,
                'paused': False,
                'next_action_at': '',
            }
        )
    return {'exit_code': 0, 'issues': [], 'errors': [], 'records': records, 'extra_present': []}


async def _status_schedules(
    *,
    client,
    args: SimpleNamespace,
    specs: Sequence[Dict[str, object]],
) -> Dict[str, object]:
    """Collect managed schedule status."""
    records: List[Dict[str, object]] = []
    for spec in specs:
        schedule_id = str(spec.get('schedule_id') or '').strip()
        if not schedule_id:
            continue
        records.append(await _describe_schedule(client=client, schedule_id=schedule_id))

    expected_ids = {str(spec.get('schedule_id') or '') for spec in specs}
    extra_present: List[str] = []
    for schedule_id in _all_managed_schedule_ids(args):
        if schedule_id in expected_ids:
            continue
        if await _schedule_exists(client=client, schedule_id=schedule_id):
            extra_present.append(schedule_id)
    return {
        'exit_code': 0,
        'issues': [],
        'errors': [],
        'records': records,
        'extra_present': extra_present,
    }


async def _describe_schedule(*, client, schedule_id: str) -> Dict[str, object]:
    """Describe one schedule and normalize status row."""
    handle = client.get_schedule_handle(schedule_id)
    try:
        description = await handle.describe()
    except Exception as exc:
        if _is_not_found_error(exc):
            return {
                'schedule_id': schedule_id,
                'present': False,
                'paused': False,
                'next_action_at': '',
                'note': 'missing',
            }
        raise
    schedule = getattr(description, 'schedule', None)
    state = getattr(schedule, 'state', None)
    paused = bool(getattr(state, 'paused', False))
    info = getattr(description, 'info', None)
    next_times = getattr(info, 'next_action_times', None)
    if not isinstance(next_times, list):
        next_times = list(next_times or [])
    next_action_at = ''
    if next_times:
        first = next_times[0]
        if hasattr(first, 'strftime'):
            next_action_at = first.strftime('%Y-%m-%dT%H:%M:%SZ')
        else:
            next_action_at = str(first)
    return {
        'schedule_id': schedule_id,
        'present': True,
        'paused': paused,
        'next_action_at': next_action_at,
        'note': str(getattr(state, 'note', '') or ''),
    }


def _build_temporal_schedule(*, args: SimpleNamespace, spec: Dict[str, object]):
    """Build Temporal schedule payload for one managed job."""
    every_minutes = max(1, int(spec.get('every_minutes', 1)))
    job_name = str(spec.get('job_name') or '').strip()
    workflow_id = '{0}-workflow'.format(_schedule_id(args, job_name))
    overlap = _resolve_overlap_policy(str(args.overlap_policy))
    catchup_seconds = _resolve_catchup_window_seconds(args=args, every_minutes=every_minutes)
    payload = {
        'job_name': job_name,
        'command': list(spec.get('command') or []),
        'source_command': list(spec.get('command') or []),
        'source_status': 'scheduled_dispatch',
        'submitted_at': _utc_now(),
        'activity_timeout_seconds': max(30, int(args.execution_timeout_seconds)),
    }
    return Schedule(
        action=ScheduleActionStartWorkflow(
            str(args.workflow_name).strip(),
            payload,
            id=workflow_id,
            task_queue=str(args.task_queue).strip(),
            execution_timeout=timedelta(seconds=max(30, int(args.execution_timeout_seconds))),
        ),
        spec=ScheduleSpec(intervals=[ScheduleIntervalSpec(every=timedelta(minutes=every_minutes))]),
        policy=SchedulePolicy(
            overlap=overlap,
            catchup_window=timedelta(seconds=max(60, int(catchup_seconds))),
            pause_on_failure=False,
        ),
        state=ScheduleState(paused=False),
    )


def _resolve_overlap_policy(raw: str):
    """Resolve overlap policy enum from user-provided token."""
    normalized = str(raw or '').strip().lower().replace('-', '_')
    if normalized not in _VALID_OVERLAP_POLICIES:
        raise typer.BadParameter(
            'overlap policy must be one of: '
            'skip, buffer_one, buffer_all, cancel_other, terminate_other, allow_all'
        )
    if ScheduleOverlapPolicy is None:  # pragma: no cover - runtime import guard
        raise ImportError('temporalio overlap policy unavailable')
    mapping = {
        'skip': ScheduleOverlapPolicy.SKIP,
        'buffer_one': ScheduleOverlapPolicy.BUFFER_ONE,
        'buffer_all': ScheduleOverlapPolicy.BUFFER_ALL,
        'cancel_other': ScheduleOverlapPolicy.CANCEL_OTHER,
        'terminate_other': ScheduleOverlapPolicy.TERMINATE_OTHER,
        'allow_all': ScheduleOverlapPolicy.ALLOW_ALL,
    }
    return mapping[normalized]


def _resolve_catchup_window_seconds(*, args: SimpleNamespace, every_minutes: int) -> int:
    """Resolve catchup window seconds with safe auto fallback."""
    configured = max(0, int(getattr(args, 'catchup_window_seconds', 0)))
    if configured > 0:
        return configured
    interval_seconds = max(60, int(every_minutes) * 60)
    timeout_seconds = max(30, int(getattr(args, 'execution_timeout_seconds', 3600)))
    return max(60, min(interval_seconds, timeout_seconds))


def _resolve_schedule_specs(
    args: SimpleNamespace,
) -> Tuple[List[Dict[str, object]], List[Dict[str, str]]]:
    """Resolve desired schedule specs from runtime settings."""
    selected_jobs = _normalize_job_names(_parse_csv(str(args.temporal_jobs)))
    if not selected_jobs:
        selected_jobs = list(KNOWN_JOB_NAMES)
    selected_set = {name for name in selected_jobs if name}

    ignored_jobs: List[Dict[str, str]] = []
    specs: List[Dict[str, object]] = []

    for name in UNSUPPORTED_JOB_NAMES:
        if name in selected_set:
            ignored_jobs.append({'job_name': name, 'reason': 'unsupported_in_periodic_schedule'})

    use_external_discovery = 'opportunity-discovery' in selected_set

    if 'single-agent-cycle' in selected_set:
        specs.append(
            _schedule_spec(
                args=args,
                job_name='single-agent-cycle',
                every_minutes=int(args.interval_minutes),
                command=_build_cycle_command(
                    args,
                    disable_opportunity_discovery=use_external_discovery,
                ),
            )
        )

    if 'opportunity-discovery' in selected_set:
        specs.append(
            _schedule_spec(
                args=args,
                job_name='opportunity-discovery',
                every_minutes=int(getattr(args, 'discovery_minutes', args.learning_minutes)),
                command=_build_opportunity_discovery_command(args),
            )
        )

    if bool(args.enable_learning):
        if 'learning-tune' in selected_set:
            specs.append(
                _schedule_spec(
                    args=args,
                    job_name='learning-tune',
                    every_minutes=int(args.learning_minutes),
                    command=_build_learning_tune_command(),
                )
            )
        if 'learning-ingest' in selected_set:
            specs.append(
                _schedule_spec(
                    args=args,
                    job_name='learning-ingest',
                    every_minutes=int(args.learning_minutes),
                    command=_build_learning_ingest_command(),
                )
            )
        if 'learning-memory-maintenance' in selected_set:
            specs.append(
                _schedule_spec(
                    args=args,
                    job_name='learning-memory-maintenance',
                    every_minutes=int(args.learning_minutes),
                    command=_build_learning_memory_maintenance_command(),
                )
            )
    return specs, ignored_jobs


def _schedule_spec(
    *,
    args: SimpleNamespace,
    job_name: str,
    every_minutes: int,
    command: Sequence[str],
) -> Dict[str, object]:
    """Create one internal schedule spec."""
    return {
        'job_name': str(job_name),
        'schedule_id': _schedule_id(args, job_name),
        'every_minutes': max(1, int(every_minutes)),
        'command': [str(part) for part in command if str(part).strip()],
    }


def _all_managed_schedule_ids(args: SimpleNamespace) -> List[str]:
    """Return all schedule IDs managed by this module."""
    return [_schedule_id(args, name) for name in KNOWN_JOB_NAMES]


def _schedule_id(args: SimpleNamespace, job_name: str) -> str:
    """Build deterministic schedule id."""
    prefix = str(args.schedule_prefix).strip().strip('-')
    normalized_job = _normalize_job_name(job_name)
    if not prefix:
        return normalized_job
    return '{0}-{1}'.format(prefix, normalized_job)


def _build_cycle_command(
    args: SimpleNamespace,
    *,
    disable_opportunity_discovery: bool = False,
) -> List[str]:
    """Build autonomy cycle command."""
    executor_mode = _resolve_cycle_executor_mode(str(getattr(args, 'cycle_executor_mode', '')))
    command = [
        sys.executable,
        '-m',
        'scripts.maintenance.run_single_agent_orchestrator',
        '--stage',
        str(args.cycle_stage).strip().lower(),
        '--profile',
        str(args.profile).strip().lower(),
        '--verify-mode',
        str(args.verify_mode).strip().lower(),
        '--executor-mode',
        executor_mode,
        '--continue-on-failure',
    ]
    if bool(disable_opportunity_discovery):
        command.append('--disable-opportunity-discovery')
    if bool(args.cycle_dry_run):
        command.append('--dry-run')
    return command


def _build_opportunity_discovery_command(args: SimpleNamespace) -> List[str]:
    """Build dedicated scout-only discovery command."""
    command = [
        sys.executable,
        '-m',
        'scripts.maintenance.run_single_agent_orchestrator',
        '--stage',
        'scout',
        '--profile',
        str(args.profile).strip().lower(),
        '--verify-mode',
        'fast',
        '--executor-mode',
        'full',
        '--continue-on-failure',
        '--enable-opportunity-discovery',
    ]
    if bool(args.cycle_dry_run):
        command.append('--dry-run')
    return command


def _build_learning_tune_command() -> List[str]:
    """Build learning tune command."""
    return [
        sys.executable,
        '-m',
        'scripts.maintenance.tune_skill_opportunity_weights',
        '--profile',
        'unattended',
    ]


def _resolve_cycle_executor_mode(raw: str) -> str:
    """Resolve and validate scheduled cycle executor mode."""
    mode = str(raw or '').strip().lower()
    if mode in _VALID_CYCLE_EXECUTOR_MODES:
        return mode
    raise typer.BadParameter('cycle-executor-mode must be full or scheduled.')


def _build_learning_ingest_command() -> List[str]:
    """Build learning ingest command."""
    return [sys.executable, '-m', 'scripts.maintenance.ingest_external_knowledge']


def _build_learning_memory_maintenance_command() -> List[str]:
    """Build learning memory maintenance command."""
    return [sys.executable, '-m', 'scripts.maintenance.maintain_autonomy_memory']


async def _schedule_exists(*, client, schedule_id: str) -> bool:
    """Return True when schedule currently exists."""
    handle = client.get_schedule_handle(schedule_id)
    try:
        await handle.describe()
    except Exception as exc:
        if _is_not_found_error(exc):
            return False
        raise
    return True


async def _delete_schedule_if_exists(*, client, schedule_id: str) -> bool:
    """Delete schedule if present and return whether deletion happened."""
    handle = client.get_schedule_handle(schedule_id)
    try:
        await handle.delete()
    except Exception as exc:
        if _is_not_found_error(exc):
            return False
        raise
    return True


def _build_payload(  # noqa: PLR0913
    *,
    action: str,
    args: SimpleNamespace,
    issues: Sequence[str],
    errors: Sequence[str],
    records: Sequence[Dict[str, object]],
    extra_present: Sequence[str],
    ignored_jobs: Sequence[Dict[str, str]],
    exit_code: int,
) -> Dict[str, object]:
    """Build normalized command payload."""
    rows = list(records)
    missing = [row['schedule_id'] for row in rows if not bool(row.get('present'))]
    paused = [row['schedule_id'] for row in rows if bool(row.get('paused'))]
    summary = {
        'expected_count': len(rows),
        'present_count': len([row for row in rows if bool(row.get('present'))]),
        'active_count': len(
            [row for row in rows if bool(row.get('present')) and not bool(row.get('paused'))]
        ),
        'missing_schedule_ids': missing,
        'paused_schedule_ids': paused,
        'extra_present_schedule_ids': list(extra_present),
        'running': len([row for row in rows if bool(row.get('present'))]) > 0,
        'healthy': not missing and not paused,
    }
    return {
        'generated_at': _utc_now(),
        'action': action,
        'address': str(args.address),
        'namespace': str(args.namespace),
        'task_queue': str(args.task_queue),
        'workflow_name': str(args.workflow_name),
        'schedule_prefix': str(args.schedule_prefix),
        'exit_code': int(exit_code),
        'issues': _dedupe_items(issues),
        'errors': _dedupe_items(errors),
        'summary': summary,
        'schedules': rows,
        'ignored_jobs': list(ignored_jobs),
    }


def _is_not_found_error(exc: Exception) -> bool:
    """Return True when Temporal error indicates missing schedule."""
    text = str(exc).strip().lower()
    if not text:
        return False
    needles = (
        'not found',
        'schedule not found',
        'statuscode.not_found',
        'code=not_found',
    )
    return any(token in text for token in needles)


def _parse_csv(raw: str) -> List[str]:
    """Parse comma-separated values preserving order."""
    values: List[str] = []
    for token in str(raw).split(','):
        item = token.strip()
        if item and item not in values:
            values.append(item)
    return values


def _normalize_job_name(raw: str) -> str:
    """Normalize one temporal job token to canonical kebab-case."""
    raw_token = str(raw or '').strip().lower()
    if not raw_token:
        return ''
    token = raw_token.replace('_', '-')
    aliased = _JOB_NAME_ALIASES.get(raw_token, _JOB_NAME_ALIASES.get(token, token))
    return str(aliased).strip().lower().replace('_', '-')


def _normalize_job_names(values: Sequence[str]) -> List[str]:
    """Normalize and dedupe job tokens in a stable order."""
    rows: List[str] = []
    for value in values:
        normalized = _normalize_job_name(value)
        if normalized and normalized not in rows:
            rows.append(normalized)
    return rows


def _run_async(coro):  # type: ignore[no-untyped-def]
    """Run coroutine with Python 3.6+ compatibility."""
    runner = getattr(asyncio, 'run', None)
    if callable(runner):
        return runner(coro)
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def _dedupe_items(items: Sequence[str]) -> List[str]:
    """Return stable deduplicated list."""
    return normalize_and_dedupe_strings(items, strip=True, drop_empty=True)


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload to path."""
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

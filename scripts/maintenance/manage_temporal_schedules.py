"""Manage Temporal schedules for Docker-first autonomous runtime."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import json
import os
import sys
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.opportunity_learning_runtime as learning_tune_bundle
import di_effect_tooling.repo.opportunity_schedule_health as schedule_health
from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import load_repo_env_values
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME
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
    from temporalio.common import RetryPolicy
except Exception:  # pragma: no cover - runtime dependency
    Client = None
    Schedule = None
    ScheduleActionStartWorkflow = None
    ScheduleIntervalSpec = None
    ScheduleOverlapPolicy = None
    SchedulePolicy = None
    ScheduleSpec = None
    ScheduleState = None
    RetryPolicy = None

# ============================================================================
# Config
# ============================================================================


def _load_temporal_domain_module():
    """Load Temporal autonomy domain metadata lazily for CLI execution."""
    return import_module('di_effect_orchestration.temporal_autonomy')


def _load_temporal_governance_module():
    """Load Temporal governance metadata lazily for CLI execution."""
    return import_module('di_effect_governance.temporal_namespace')


SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_MANAGE_TEMPORAL_SCHEDULES_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/manage_temporal_schedules.toml')
_PROFILE_PKGDATA_REL = (
    'pkgdata',
    'profiles',
    'automation',
    'manage_temporal_schedules.toml',
)
temporal_domain = _load_temporal_domain_module()
temporal_governance = _load_temporal_governance_module()
KNOWN_JOB_NAMES = temporal_domain.KNOWN_JOB_NAMES
UNSUPPORTED_JOB_NAMES = temporal_domain.UNSUPPORTED_JOB_NAMES
ENABLED_JOB_NAMES = temporal_domain.DEFAULT_ENABLED_JOB_NAMES
_JOB_NAME_ALIASES = temporal_domain.JOB_NAME_ALIASES
_JOB_WORKFLOW_NAMES = temporal_domain.JOB_WORKFLOW_NAMES
_JOB_METADATA = temporal_domain.JOB_METADATA
_JOB_TEMPORAL_CONTRACTS = temporal_domain.JOB_TEMPORAL_CONTRACTS
_DEFAULT_WORKFLOW_TEMPLATE = temporal_domain.DEFAULT_WORKFLOW_TEMPLATE
VALID_ACTIONS = frozenset({'apply', 'status', 'doctor', 'remove'})
_AUTONOMY_PROFILE_ENV = 'AUTONOMY_PROFILE'
_AUTONOMY_CYCLE_STAGE_ENV = 'AUTONOMY_CYCLE_STAGE'
_AUTONOMY_VERIFY_MODE_ENV = 'AUTONOMY_VERIFY_MODE'
_AUTONOMY_CYCLE_EXECUTOR_MODE_ENV = 'AUTONOMY_CYCLE_EXECUTOR_MODE'
_AUTONOMY_INTERVAL_MINUTES_ENV = 'AUTONOMY_INTERVAL_MINUTES'
_AUTONOMY_DISCOVERY_MINUTES_ENV = 'AUTONOMY_DISCOVERY_MINUTES'
_AUTONOMY_LEARNING_MINUTES_ENV = 'AUTONOMY_LEARNING_MINUTES'
_AUTONOMY_ENABLE_LEARNING_ENV = 'AUTONOMY_ENABLE_LEARNING'
_AUTONOMY_TEMPORAL_JOBS_ENV = 'AUTONOMY_TEMPORAL_JOBS'
_AUTONOMY_TEMPORAL_ADDRESS_ENV = 'AUTONOMY_TEMPORAL_ADDRESS'
_AUTONOMY_TEMPORAL_NAMESPACE_ENV = 'AUTONOMY_TEMPORAL_NAMESPACE'
_AUTONOMY_TEMPORAL_TASK_QUEUE_ENV = 'AUTONOMY_TEMPORAL_TASK_QUEUE'
_AUTONOMY_TEMPORAL_WORKFLOW_NAME_ENV = 'AUTONOMY_TEMPORAL_WORKFLOW_NAME'
_AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS_ENV = 'AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS'
_AUTONOMY_TEMPORAL_START_TIMEOUT_SECONDS_ENV = 'AUTONOMY_TEMPORAL_START_TIMEOUT_SECONDS'
_AUTONOMY_TEMPORAL_OVERLAP_POLICY_ENV = 'AUTONOMY_TEMPORAL_OVERLAP_POLICY'
_AUTONOMY_TEMPORAL_CATCHUP_WINDOW_SECONDS_ENV = 'AUTONOMY_TEMPORAL_CATCHUP_WINDOW_SECONDS'
_DEFAULT_TEMPORAL_ADDRESS = 'localhost:7233'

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


def _load_repo_env_defaults() -> Dict[str, str]:
    """Load tracked repo env defaults for schedule runtime fallbacks."""
    try:
        loaded = load_repo_env_values(repo_root())
    except Exception:
        return {}
    return {str(key): str(value) for key, value in loaded.items()}


def _resolve_profile_override_path() -> Optional[Path]:
    """Resolve the active schedule profile override path, if any."""
    raw = str(os.environ.get(_PROFILE_ENV, '')).strip()
    if raw:
        candidate = Path(raw).expanduser()
        if not candidate.is_absolute():
            candidate = Path.cwd().resolve() / candidate
        return candidate.resolve()
    candidate = (repo_root() / _PROFILE_DEFAULT_REL).resolve()
    return candidate if candidate.is_file() else None


def _load_profile_override_defaults() -> Dict[str, object]:
    """Load only the override defaults table for precedence decisions."""
    path = _resolve_profile_override_path()
    if path is None or not path.is_file():
        return {}
    try:
        payload = tomllib.loads(read_text(path, encoding='utf-8-sig'))
    except Exception:
        return {}
    defaults = payload.get('defaults')
    return defaults if isinstance(defaults, dict) else {}


_REPO_ENV_DEFAULTS = _load_repo_env_defaults()
_PROFILE_OVERRIDE_DEFAULTS = _load_profile_override_defaults()


def _profile_override_has(name: str) -> bool:
    """Return whether the active override file explicitly sets one default key."""
    return str(name) in _PROFILE_OVERRIDE_DEFAULTS


def _env_default_value(env_key: Optional[str]) -> Optional[str]:
    """Resolve one env-backed default from process env or tracked repo env."""
    if not env_key:
        return None
    env_value = _optional_profile_text(os.environ.get(env_key))
    if env_value:
        return env_value
    return _optional_profile_text(_REPO_ENV_DEFAULTS.get(env_key))


def _parse_bool_text(value: str) -> Optional[bool]:
    """Parse one relaxed boolean token from text."""
    token = str(value or '').strip().lower()
    if token in {'1', 'true', 'yes', 'on'}:
        return True
    if token in {'0', 'false', 'no', 'off'}:
        return False
    return None


def _resolve_profile_string_default(
    profile_key: str, *, env_key: Optional[str], fallback: str
) -> str:
    """Resolve one string default with override profile taking precedence."""
    if _profile_override_has(profile_key):
        return _optional_profile_text(_PROFILE['defaults'][profile_key]) or fallback
    env_value = _env_default_value(env_key)
    if env_value:
        return env_value
    return _optional_profile_text(_PROFILE['defaults'][profile_key]) or fallback


def _resolve_profile_int_default(
    profile_key: str,
    *,
    env_key: Optional[str],
    minimum: int,
) -> int:
    """Resolve one integer default with env fallback when profile does not override."""
    if _profile_override_has(profile_key):
        return int(_PROFILE['defaults'][profile_key])
    env_value = _env_default_value(env_key)
    if env_value is not None:
        try:
            parsed = int(env_value)
        except (TypeError, ValueError):
            parsed = None
        if parsed is not None and parsed >= minimum:
            return parsed
    return int(_PROFILE['defaults'][profile_key])


def _resolve_profile_bool_default(profile_key: str, *, env_key: Optional[str]) -> bool:
    """Resolve one boolean default with env fallback when profile does not override."""
    if _profile_override_has(profile_key):
        return bool(_PROFILE['defaults'][profile_key])
    env_value = _env_default_value(env_key)
    if env_value is not None:
        parsed = _parse_bool_text(env_value)
        if parsed is not None:
            return parsed
    return bool(_PROFILE['defaults'][profile_key])


def _resolve_default_address() -> str:
    """Resolve the default Temporal address from profile/env/repo env contract."""
    return _resolve_profile_string_default(
        'address',
        env_key=_AUTONOMY_TEMPORAL_ADDRESS_ENV,
        fallback=_DEFAULT_TEMPORAL_ADDRESS,
    )


_default_namespace = _resolve_profile_string_default(
    'namespace',
    env_key=_AUTONOMY_TEMPORAL_NAMESPACE_ENV,
    fallback=temporal_governance.CANONICAL_NAMESPACE,
)
_default_workflow_name = _resolve_profile_string_default(
    'workflow_name',
    env_key=_AUTONOMY_TEMPORAL_WORKFLOW_NAME_ENV,
    fallback=_DEFAULT_WORKFLOW_TEMPLATE,
)
_default_schedule_prefix = (
    _optional_profile_text(_PROFILE['defaults']['schedule_prefix']) or AUTONOMY_COMPOSE_PROJECT_NAME
)
_default_temporal_jobs = _resolve_profile_string_default(
    'temporal_jobs',
    env_key=_AUTONOMY_TEMPORAL_JOBS_ENV,
    fallback=','.join(ENABLED_JOB_NAMES + UNSUPPORTED_JOB_NAMES),
)

_DEFAULTS = SimpleNamespace(
    action=str(_PROFILE['defaults']['action']),
    address=_resolve_default_address(),
    namespace=_default_namespace,
    task_queue=_resolve_profile_string_default(
        'task_queue',
        env_key=_AUTONOMY_TEMPORAL_TASK_QUEUE_ENV,
        fallback='di-effect-command',
    ),
    workflow_name=_default_workflow_name,
    schedule_prefix=_default_schedule_prefix,
    temporal_jobs=_default_temporal_jobs,
    profile=_resolve_profile_string_default(
        'profile',
        env_key=_AUTONOMY_PROFILE_ENV,
        fallback=str(_PROFILE['defaults']['profile']),
    ),
    cycle_stage=_resolve_profile_string_default(
        'cycle_stage',
        env_key=_AUTONOMY_CYCLE_STAGE_ENV,
        fallback=str(_PROFILE['defaults']['cycle_stage']),
    ),
    verify_mode=_resolve_profile_string_default(
        'verify_mode',
        env_key=_AUTONOMY_VERIFY_MODE_ENV,
        fallback=str(_PROFILE['defaults']['verify_mode']),
    ),
    cycle_executor_mode=_resolve_profile_string_default(
        'cycle_executor_mode',
        env_key=_AUTONOMY_CYCLE_EXECUTOR_MODE_ENV,
        fallback=str(_PROFILE['defaults']['cycle_executor_mode']),
    ),
    cycle_dry_run=bool(_PROFILE['defaults']['cycle_dry_run']),
    interval_minutes=_resolve_profile_int_default(
        'interval_minutes',
        env_key=_AUTONOMY_INTERVAL_MINUTES_ENV,
        minimum=1,
    ),
    enable_learning=_resolve_profile_bool_default(
        'enable_learning',
        env_key=_AUTONOMY_ENABLE_LEARNING_ENV,
    ),
    discovery_minutes=_resolve_profile_int_default(
        'discovery_minutes',
        env_key=_AUTONOMY_DISCOVERY_MINUTES_ENV,
        minimum=1,
    ),
    learning_minutes=_resolve_profile_int_default(
        'learning_minutes',
        env_key=_AUTONOMY_LEARNING_MINUTES_ENV,
        minimum=1,
    ),
    execution_timeout_seconds=_resolve_profile_int_default(
        'execution_timeout_seconds',
        env_key=_AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS_ENV,
        minimum=30,
    ),
    start_timeout_seconds=_resolve_profile_int_default(
        'start_timeout_seconds',
        env_key=_AUTONOMY_TEMPORAL_START_TIMEOUT_SECONDS_ENV,
        minimum=1,
    ),
    overlap_policy=_resolve_profile_string_default(
        'overlap_policy',
        env_key=_AUTONOMY_TEMPORAL_OVERLAP_POLICY_ENV,
        fallback=str(_PROFILE['defaults']['overlap_policy']),
    ),
    catchup_window_seconds=_resolve_profile_int_default(
        'catchup_window_seconds',
        env_key=_AUTONOMY_TEMPORAL_CATCHUP_WINDOW_SECONDS_ENV,
        minimum=0,
    ),
    report_path=str(_PROFILE['defaults']['report_path'] or AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON),
    require_present=bool(_PROFILE['defaults']['require_present']),
    require_active=bool(_PROFILE['defaults']['require_active']),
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
        help='Schedule catchup window. 0 disables backfill (mapped to minimal window).',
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
        schedule_health.build_schedule_run_summary(
            action=payload.get('action'),
            exit_code=payload.get('exit_code'),
            summary=payload.get('summary'),
        )
    )
    return int(payload.get('exit_code', 1))


def _execute(args: SimpleNamespace) -> Dict[str, object]:
    """Execute schedule action and return payload without writing files."""
    action = str(args.action).strip().lower()
    if action not in VALID_ACTIONS:
        raise typer.BadParameter('action must be one of: apply, status, doctor, remove')

    root = repo_root()
    artifact_health = schedule_health.load_schedule_artifact_health(root)
    skill_discovery = dict(artifact_health.get('skill_discovery') or {})
    skill_sync = dict(artifact_health.get('skill_sync') or {})
    refactor_sync = dict(artifact_health.get('refactor_sync') or {})
    specs, ignored_jobs = _resolve_schedule_specs(
        args, skill_discovery=skill_discovery, skill_sync=skill_sync, refactor_sync=refactor_sync
    )
    warnings: List[str] = []
    issues: List[str] = []
    errors: List[str] = []
    records: List[Dict[str, object]] = []
    extra_present: List[str] = []

    def _payload(exit_code: int) -> Dict[str, object]:
        return _build_payload(
            action=action,
            args=args,
            warnings=warnings,
            issues=issues,
            errors=errors,
            records=records,
            extra_present=extra_present,
            ignored_jobs=ignored_jobs,
            desired_specs=specs,
            skill_discovery=skill_discovery,
            skill_sync=skill_sync,
            refactor_sync=refactor_sync,
            exit_code=exit_code,
        )

    if action == 'doctor':
        issues.extend(schedule_health.skill_discovery_doctor_issues(skill_discovery))
        warnings.extend(schedule_health.skill_sync_doctor_warnings(skill_sync))

    if Client is None or Schedule is None:
        issues.append('temporalio_unavailable')
        return _payload(2)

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
        return _payload(1)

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
    return _payload(exit_code)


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
    schedule_id = str(spec.get('schedule_id') or _schedule_id(args, job_name)).strip()
    workflow_id = '{0}-workflow'.format(schedule_id)
    workflow_name = str(
        spec.get('workflow_name') or _resolve_schedule_workflow_name(args=args, job_name=job_name)
    ).strip()
    overlap = _resolve_overlap_policy(str(args.overlap_policy))
    catchup_seconds = _resolve_catchup_window_seconds(args=args, every_minutes=every_minutes)
    job_metadata = dict(spec.get('metadata') or {})
    execution_timeout_seconds = max(
        30, int(spec.get('execution_timeout_seconds', args.execution_timeout_seconds))
    )
    temporal_contract = dict(spec.get('temporal_contract') or {})
    run_timeout_seconds = max(
        execution_timeout_seconds,
        int(temporal_contract.get('run_timeout_seconds', execution_timeout_seconds)),
    )
    task_timeout_seconds = max(
        1,
        int(
            temporal_contract.get(
                'task_timeout_seconds',
                min(120, execution_timeout_seconds),
            )
        ),
    )
    payload = {
        'job_name': job_name,
        'schedule_id': schedule_id,
        'workflow_name': workflow_name,
        'workflow_id': workflow_id,
        'namespace': str(args.namespace).strip(),
        'task_queue': str(args.task_queue).strip(),
        'interval_minutes': every_minutes,
        'profile': str(args.profile).strip().lower(),
        'cycle_stage': str(args.cycle_stage).strip().lower(),
        'verify_mode': str(args.verify_mode).strip().lower(),
        'cycle_executor_mode': str(getattr(args, 'cycle_executor_mode', '')).strip().lower(),
        'job_metadata': job_metadata,
        'command': list(spec.get('command') or []),
        'source_command': list(spec.get('command') or []),
        'source_status': 'scheduled_dispatch',
        'submitted_at': _utc_now(),
        'activity_timeout_seconds': execution_timeout_seconds,
        'temporal_contract': temporal_contract,
    }
    retry_policy = _build_retry_policy(temporal_contract)
    static_summary = _build_static_summary(
        job_name=job_name,
        every_minutes=every_minutes,
        job_metadata=job_metadata,
    )
    static_details = _build_static_details(
        job_name=job_name,
        schedule_id=schedule_id,
        workflow_name=workflow_name,
        task_queue=str(args.task_queue).strip(),
        namespace=str(args.namespace).strip(),
        every_minutes=every_minutes,
        execution_timeout_seconds=execution_timeout_seconds,
        run_timeout_seconds=run_timeout_seconds,
        task_timeout_seconds=task_timeout_seconds,
        overlap_policy=str(args.overlap_policy),
        job_metadata=job_metadata,
    )
    memo = _build_schedule_memo(
        args=args,
        spec=spec,
        schedule_id=schedule_id,
        workflow_id=workflow_id,
        workflow_name=workflow_name,
        execution_timeout_seconds=execution_timeout_seconds,
        run_timeout_seconds=run_timeout_seconds,
        task_timeout_seconds=task_timeout_seconds,
        temporal_contract=temporal_contract,
    )
    return Schedule(
        action=ScheduleActionStartWorkflow(
            workflow_name,
            payload,
            id=workflow_id,
            task_queue=str(args.task_queue).strip(),
            execution_timeout=timedelta(seconds=execution_timeout_seconds),
            run_timeout=timedelta(seconds=run_timeout_seconds),
            task_timeout=timedelta(seconds=task_timeout_seconds),
            retry_policy=retry_policy,
            memo=memo,
            static_summary=static_summary,
            static_details=static_details,
        ),
        spec=ScheduleSpec(intervals=[ScheduleIntervalSpec(every=timedelta(minutes=every_minutes))]),
        policy=SchedulePolicy(
            overlap=overlap,
            catchup_window=timedelta(seconds=max(0, int(catchup_seconds))),
            pause_on_failure=False,
        ),
        state=ScheduleState(paused=False),
    )


def _build_retry_policy(temporal_contract: Dict[str, object]):
    """Build Temporal retry policy from resolved contract."""
    return temporal_domain.build_retry_policy(
        temporal_contract=temporal_contract,
        retry_policy_cls=RetryPolicy,
        timedelta_factory=timedelta,
    )


def _build_schedule_memo(  # noqa: PLR0913
    *,
    args: SimpleNamespace,
    spec: Dict[str, object],
    schedule_id: str,
    workflow_id: str,
    workflow_name: str,
    execution_timeout_seconds: int,
    run_timeout_seconds: int,
    task_timeout_seconds: int,
    temporal_contract: Dict[str, object],
) -> Dict[str, Any]:
    """Build schedule memo metadata for workflow visibility."""
    return temporal_domain.build_schedule_memo(
        namespace=str(args.namespace).strip(),
        task_queue=str(args.task_queue).strip(),
        profile=str(args.profile).strip().lower(),
        cycle_stage=str(args.cycle_stage).strip().lower(),
        verify_mode=str(args.verify_mode).strip().lower(),
        cycle_executor_mode=str(getattr(args, 'cycle_executor_mode', '')).strip().lower(),
        overlap_policy=str(args.overlap_policy).strip().lower(),
        job_name=str(spec.get('job_name') or '').strip(),
        schedule_id=schedule_id,
        workflow_id=workflow_id,
        workflow_name=workflow_name,
        every_minutes=max(1, int(spec.get('every_minutes', 1))),
        execution_timeout_seconds=execution_timeout_seconds,
        run_timeout_seconds=run_timeout_seconds,
        task_timeout_seconds=task_timeout_seconds,
        command=list(spec.get('command') or []),
        metadata=dict(spec.get('metadata') or {}),
        temporal_contract=temporal_contract,
    )


def _build_static_summary(
    *,
    job_name: str,
    every_minutes: int,
    job_metadata: Dict[str, str],
) -> str:
    """Build static workflow summary for Temporal UI."""
    return temporal_domain.build_static_summary(
        job_name=job_name,
        every_minutes=every_minutes,
        job_metadata=job_metadata,
    )


def _build_static_details(  # noqa: PLR0913
    *,
    job_name: str,
    schedule_id: str,
    workflow_name: str,
    task_queue: str,
    namespace: str,
    every_minutes: int,
    execution_timeout_seconds: int,
    run_timeout_seconds: int,
    task_timeout_seconds: int,
    overlap_policy: str,
    job_metadata: Dict[str, str],
) -> str:
    """Build static workflow details for Temporal UI."""
    return temporal_domain.build_static_details(
        job_name=job_name,
        schedule_id=schedule_id,
        workflow_name=workflow_name,
        task_queue=task_queue,
        namespace=namespace,
        every_minutes=every_minutes,
        execution_timeout_seconds=execution_timeout_seconds,
        run_timeout_seconds=run_timeout_seconds,
        task_timeout_seconds=task_timeout_seconds,
        overlap_policy=overlap_policy,
        job_metadata=job_metadata,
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
    """Resolve catchup window seconds; map 0 to 1 because Temporal treats 0 as unset."""
    _ = every_minutes
    configured = int(getattr(args, 'catchup_window_seconds', 0))
    if configured <= 0:
        return 1
    return configured


def _resolve_schedule_workflow_name(*, args: SimpleNamespace, job_name: str) -> str:
    """Resolve workflow name for one job with backward-compatible template handling."""
    template = str(getattr(args, 'workflow_name', '') or '').strip() or _DEFAULT_WORKFLOW_TEMPLATE
    return temporal_domain.resolve_schedule_workflow_name(template=template, job_name=job_name)


def _job_metadata(
    job_name: str,
    skill_discovery: Optional[Dict[str, object]],
    skill_sync: Optional[Dict[str, object]],
    refactor_sync: Optional[Dict[str, object]],
) -> Dict[str, str]:
    """Return UI metadata for one managed schedule job."""
    return schedule_health.augment_schedule_job_metadata(
        job_name=job_name,
        metadata=dict(_JOB_METADATA.get(job_name) or {}),
        skill_discovery=skill_discovery,
        skill_sync=skill_sync,
        refactor_sync=refactor_sync,
    )


def _resolve_schedule_specs(
    args: SimpleNamespace,
    *,
    skill_discovery: Optional[Dict[str, object]] = None,
    skill_sync: Optional[Dict[str, object]] = None,
    refactor_sync: Optional[Dict[str, object]] = None,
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
    use_external_learning = bool(args.enable_learning) and any(
        job in selected_set
        for job in (
            'learning-tune',
            'learning-ingest',
            'learning-memory-maintenance',
        )
    )

    if 'single-agent-cycle' in selected_set:
        specs.append(
            _schedule_spec(
                args=args,
                job_name='single-agent-cycle',
                every_minutes=int(args.interval_minutes),
                command=_build_cycle_command(
                    args,
                    disable_opportunity_discovery=use_external_discovery,
                    disable_scout_role=use_external_discovery,
                    disable_curator_role=use_external_learning,
                ),
                workflow_name=_resolve_schedule_workflow_name(
                    args=args, job_name='single-agent-cycle'
                ),
                metadata=_job_metadata(
                    'single-agent-cycle', skill_discovery, skill_sync, refactor_sync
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
                workflow_name=_resolve_schedule_workflow_name(
                    args=args, job_name='opportunity-discovery'
                ),
                metadata=_job_metadata(
                    'opportunity-discovery', skill_discovery, skill_sync, refactor_sync
                ),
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
                    workflow_name=_resolve_schedule_workflow_name(
                        args=args, job_name='learning-tune'
                    ),
                    metadata=_job_metadata(
                        'learning-tune', skill_discovery, skill_sync, refactor_sync
                    ),
                )
            )
        if 'learning-ingest' in selected_set:
            specs.append(
                _schedule_spec(
                    args=args,
                    job_name='learning-ingest',
                    every_minutes=int(args.learning_minutes),
                    command=_build_learning_ingest_command(),
                    workflow_name=_resolve_schedule_workflow_name(
                        args=args, job_name='learning-ingest'
                    ),
                    metadata=dict(_JOB_METADATA.get('learning-ingest') or {}),
                )
            )
        if 'learning-memory-maintenance' in selected_set:
            specs.append(
                _schedule_spec(
                    args=args,
                    job_name='learning-memory-maintenance',
                    every_minutes=int(args.learning_minutes),
                    command=_build_learning_memory_maintenance_command(),
                    workflow_name=_resolve_schedule_workflow_name(
                        args=args, job_name='learning-memory-maintenance'
                    ),
                    metadata=dict(_JOB_METADATA.get('learning-memory-maintenance') or {}),
                )
            )
    return specs, ignored_jobs


def _schedule_spec(
    *,
    args: SimpleNamespace,
    job_name: str,
    every_minutes: int,
    command: Sequence[str],
    workflow_name: str,
    metadata: Optional[Dict[str, str]] = None,
    execution_timeout_seconds: Optional[int] = None,
) -> Dict[str, object]:
    """Create one internal schedule spec."""
    resolved_timeout = (
        max(30, int(execution_timeout_seconds))
        if execution_timeout_seconds is not None
        else max(30, int(getattr(args, 'execution_timeout_seconds', 3600)))
    )
    resolved_metadata = dict(metadata or {})
    temporal_contract = _resolve_job_temporal_contract(
        job_name=job_name,
        execution_timeout_seconds=resolved_timeout,
    )
    return {
        'job_name': str(job_name),
        'schedule_id': _schedule_id(args, job_name),
        'workflow_name': str(workflow_name).strip(),
        'every_minutes': max(1, int(every_minutes)),
        'execution_timeout_seconds': resolved_timeout,
        'metadata': resolved_metadata,
        'temporal_contract': temporal_contract,
        'command': [str(part) for part in command if str(part).strip()],
    }


def _resolve_job_temporal_contract(
    *,
    job_name: str,
    execution_timeout_seconds: int,
) -> Dict[str, object]:
    """Resolve per-job Temporal contract defaults."""
    return temporal_domain.resolve_job_temporal_contract(
        job_name=job_name,
        execution_timeout_seconds=execution_timeout_seconds,
        default_contracts=_JOB_TEMPORAL_CONTRACTS,
    )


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
    disable_scout_role: bool = False,
    disable_curator_role: bool = False,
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
    if bool(disable_scout_role):
        command.append('--disable-scout-role')
    if bool(disable_curator_role):
        command.append('--disable-curator-role')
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
    return learning_tune_bundle.build_bundle_command(profile='unattended', fail_fast=False)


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
    warnings: Sequence[str] = (),
    desired_specs: Sequence[Dict[str, object]] = (),
    skill_discovery: Optional[Dict[str, object]] = None,
    skill_sync: Optional[Dict[str, object]] = None,
    refactor_sync: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Build normalized command payload."""
    rows = list(records)
    desired_jobs = schedule_health.build_schedule_desired_jobs(desired_specs)
    warning_rows = _dedupe_items(warnings)
    summary = schedule_health.build_schedule_summary(
        records=rows,
        extra_present=extra_present,
        warnings=warning_rows,
        issues=issues,
        errors=errors,
        skill_discovery=skill_discovery,
        skill_sync=skill_sync,
        refactor_sync=refactor_sync,
    )
    return {
        'generated_at': _utc_now(),
        'action': action,
        'address': str(args.address),
        'namespace': str(args.namespace),
        'task_queue': str(args.task_queue),
        'workflow_name': str(args.workflow_name),
        'schedule_prefix': str(args.schedule_prefix),
        'exit_code': int(exit_code),
        'warnings': warning_rows,
        'issues': _dedupe_items(issues),
        'errors': _dedupe_items(errors),
        'summary': summary,
        'artifact_health': dict(summary.get('artifact_health') or {}),
        'desired_jobs': desired_jobs,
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
    return temporal_domain.normalize_job_name(raw)


def _normalize_job_names(values: Sequence[str]) -> List[str]:
    """Normalize and dedupe job tokens in a stable order."""
    return temporal_domain.normalize_job_names(values)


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

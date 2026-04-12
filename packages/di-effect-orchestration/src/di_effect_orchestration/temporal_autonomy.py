"""Temporal autonomy contract helpers.

Responsibility: Centralize job contracts and retry semantics for Temporal orchestration.
Usage: Import these helpers from schedule management and Temporal worker scripts.
Boundary: Pure contract logic only; no Temporal client calls or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Any
from typing import Collection
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_compat.datetime import datetime_fromisoformat

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_runtime_fact_record',
    'build_execution_record',
    'build_execution_report',
    'build_schedule_payload',
    'runtime_fact_row_timestamp',
    'DEFAULT_ENABLED_JOB_NAMES',
    'DEFAULT_RETRYABLE_REASONS',
    'DEFAULT_WORKFLOW_TEMPLATE',
    'JOB_METADATA',
    'JOB_NAME_ALIASES',
    'JOB_TEMPORAL_CONTRACTS',
    'JOB_WORKFLOW_NAMES',
    'KNOWN_JOB_NAMES',
    'UNSUPPORTED_JOB_NAMES',
    'build_retry_policy',
    'build_retryable_failure_exception',
    'build_schedule_memo',
    'build_static_details',
    'build_static_summary',
    'load_runtime_fact_rows',
    'normalize_job_name',
    'normalize_job_names',
    'normalize_runtime_fact_row',
    'resolve_job_temporal_contract',
    'resolve_schedule_workflow_name',
]

# ============================================================================
# Types and Constants
# ============================================================================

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

JOB_NAME_ALIASES = {
    'single_agent_cycle': 'single-agent-cycle',
    'single_agent_cycle_once': 'single-agent-cycle-once',
    'opportunity_discovery': 'opportunity-discovery',
    'learning_tune': 'learning-tune',
    'learning_ingest': 'learning-ingest',
    'learning_memory_maintenance': 'learning-memory-maintenance',
}

JOB_WORKFLOW_NAMES = {
    'single-agent-cycle': 'di-effect.single-agent-cycle',
    'opportunity-discovery': 'di-effect.opportunity-discovery',
    'learning-tune': 'di-effect.learning-tune',
    'learning-ingest': 'di-effect.learning-ingest',
    'learning-memory-maintenance': 'di-effect.learning-memory-maintenance',
}

JOB_METADATA = {
    'single-agent-cycle': {
        'lane': 'delivery',
        'purpose': 'Run architect+executor+verifier+governor delivery loop.',
        'domain': 'autonomy_delivery',
    },
    'opportunity-discovery': {
        'lane': 'discovery',
        'purpose': 'Discover refactor and skill opportunities.',
        'domain': 'autonomy_discovery',
    },
    'learning-tune': {
        'lane': 'learning',
        'purpose': 'Tune skill/refactor opportunity model weights.',
        'domain': 'autonomy_learning',
    },
    'learning-ingest': {
        'lane': 'learning',
        'purpose': 'Ingest external knowledge into autonomy memory.',
        'domain': 'autonomy_learning',
    },
    'learning-memory-maintenance': {
        'lane': 'learning',
        'purpose': 'Run autonomy memory retention and compaction.',
        'domain': 'autonomy_learning',
    },
}

JOB_TEMPORAL_CONTRACTS = {
    'single-agent-cycle': {
        'activity_name': 'di-effect.run_shell_command',
        'retry': {
            'initial_interval_seconds': 120,
            'backoff_coefficient': 2.0,
            'maximum_interval_seconds': 900,
            'maximum_attempts': 1,
            'non_retryable_error_types': ['NonRetryableCommandFailure'],
        },
        'run_timeout_padding_seconds': 600,
        'task_timeout_seconds': 120,
    },
    'opportunity-discovery': {
        'activity_name': 'di-effect.run_shell_command',
        'retry': {
            'initial_interval_seconds': 45,
            'backoff_coefficient': 2.0,
            'maximum_interval_seconds': 300,
            'maximum_attempts': 3,
            'non_retryable_error_types': ['NonRetryableCommandFailure'],
        },
        'run_timeout_padding_seconds': 240,
        'task_timeout_seconds': 90,
    },
    'learning-tune': {
        'activity_name': 'di-effect.run_shell_command',
        'retry': {
            'initial_interval_seconds': 30,
            'backoff_coefficient': 2.0,
            'maximum_interval_seconds': 180,
            'maximum_attempts': 3,
            'non_retryable_error_types': ['NonRetryableCommandFailure'],
        },
        'run_timeout_padding_seconds': 180,
        'task_timeout_seconds': 60,
    },
    'learning-ingest': {
        'activity_name': 'di-effect.run_shell_command',
        'retry': {
            'initial_interval_seconds': 30,
            'backoff_coefficient': 2.0,
            'maximum_interval_seconds': 180,
            'maximum_attempts': 3,
            'non_retryable_error_types': ['NonRetryableCommandFailure'],
        },
        'run_timeout_padding_seconds': 180,
        'task_timeout_seconds': 60,
    },
    'learning-memory-maintenance': {
        'activity_name': 'di-effect.run_shell_command',
        'retry': {
            'initial_interval_seconds': 30,
            'backoff_coefficient': 2.0,
            'maximum_interval_seconds': 180,
            'maximum_attempts': 3,
            'non_retryable_error_types': ['NonRetryableCommandFailure'],
        },
        'run_timeout_padding_seconds': 180,
        'task_timeout_seconds': 60,
    },
}

DEFAULT_WORKFLOW_TEMPLATE = 'di-effect.{job_name}'

DEFAULT_RETRYABLE_REASONS = frozenset(
    {
        'command_timed_out',
        'temporal_submit_failed',
        'worker_unavailable',
    }
)
_EXECUTION_CONTEXT_FIELDS = (
    'source',
    'stage',
    'label',
    'profile',
    'job_name',
    'workflow_id',
    'workflow_name',
    'schedule_id',
    'namespace',
    'task_queue',
    'run_id',
    'cycle_stage',
    'verify_mode',
    'cycle_executor_mode',
    'source_status',
)

# ============================================================================
# Public API
# ============================================================================


def normalize_job_name(raw: object) -> str:
    """Normalize one temporal job token to canonical kebab-case.

    Args:
        raw (object): Raw job token.

    Returns:
        str: Canonical kebab-case job token.
    """
    raw_token = str(raw or '').strip().lower()
    if not raw_token:
        return ''
    token = raw_token.replace('_', '-')
    aliased = JOB_NAME_ALIASES.get(raw_token, JOB_NAME_ALIASES.get(token, token))
    return str(aliased).strip().lower().replace('_', '-')


def normalize_job_names(values: Iterable[object]) -> List[str]:
    """Normalize and dedupe job tokens in a stable order.

    Args:
        values (Iterable[object]): Raw job tokens.

    Returns:
        List[str]: Canonical job tokens with stable de-duplication.
    """
    rows = []
    for value in values:
        normalized = normalize_job_name(value)
        if normalized and normalized not in rows:
            rows.append(normalized)
    return rows


def resolve_schedule_workflow_name(*, template: str, job_name: str) -> str:
    """Resolve workflow name with backward-compatible template handling.

    Args:
        template (str): Workflow name template.
        job_name (str): Canonical or raw job name.

    Returns:
        str: Resolved workflow name.
    """
    normalized_job = normalize_job_name(job_name)
    resolved_template = str(template or '').strip() or DEFAULT_WORKFLOW_TEMPLATE
    if resolved_template == 'di-effect.command':
        return str(JOB_WORKFLOW_NAMES.get(normalized_job, resolved_template))
    if '{job_name}' in resolved_template or '{job}' in resolved_template:
        return str(
            resolved_template.format(
                job_name=normalized_job,
                job=normalized_job.replace('-', '_'),
            )
        )
    return resolved_template


def resolve_job_temporal_contract(
    *,
    job_name: str,
    execution_timeout_seconds: int,
    default_contracts: Optional[Mapping[str, Mapping[str, Any]]] = None,
) -> Dict[str, object]:
    """Resolve per-job Temporal contract defaults.

    Args:
        job_name (str): Job name to resolve.
        execution_timeout_seconds (int): Requested execution timeout in seconds.
        default_contracts (Optional[Mapping[str, Mapping[str, Any]]]): Optional
            contract override mapping.

    Returns:
        Dict[str, object]: Resolved Temporal contract payload.
    """
    contract_map = default_contracts if default_contracts is not None else JOB_TEMPORAL_CONTRACTS
    normalized_job = normalize_job_name(job_name)
    base = dict(contract_map.get(normalized_job) or {})
    retry = dict(base.get('retry') or {})
    run_padding_seconds = max(0, int(base.get('run_timeout_padding_seconds', 0) or 0))
    task_timeout_seconds = int(base.get('task_timeout_seconds', 0) or 0)
    if task_timeout_seconds <= 0:
        task_timeout_seconds = min(120, max(30, int(execution_timeout_seconds)))
    run_timeout_seconds = max(
        int(execution_timeout_seconds),
        int(execution_timeout_seconds) + run_padding_seconds,
    )
    return {
        'activity_name': str(base.get('activity_name') or 'di-effect.run_shell_command'),
        'retry': {
            'initial_interval_seconds': max(1, int(retry.get('initial_interval_seconds', 30))),
            'backoff_coefficient': float(retry.get('backoff_coefficient', 2.0)),
            'maximum_interval_seconds': max(
                1,
                int(
                    retry.get(
                        'maximum_interval_seconds',
                        max(60, int(execution_timeout_seconds // 2)),
                    )
                ),
            ),
            'maximum_attempts': max(1, int(retry.get('maximum_attempts', 1))),
            'non_retryable_error_types': [
                str(item).strip()
                for item in list(retry.get('non_retryable_error_types') or [])
                if str(item).strip()
            ],
        },
        'run_timeout_seconds': run_timeout_seconds,
        'task_timeout_seconds': max(1, int(task_timeout_seconds)),
    }


def build_retry_policy(
    *,
    temporal_contract: Mapping[str, object],
    retry_policy_cls: Any,
    timedelta_factory: Any,
) -> Optional[object]:
    """Build Temporal retry policy from resolved contract.

    Args:
        temporal_contract (Mapping[str, object]): Resolved Temporal contract payload.
        retry_policy_cls (Any): RetryPolicy class or constructor.
        timedelta_factory (Any): ``datetime.timedelta``-compatible factory.

    Returns:
        Optional[object]: Instantiated retry policy, or None when unavailable.
    """
    if retry_policy_cls is None:
        return None
    retry = temporal_contract.get('retry')
    if not isinstance(retry, dict):
        return None
    retry_values = cast(Dict[str, object], retry)
    initial_interval_seconds = max(
        1,
        int(cast(Any, retry_values.get('initial_interval_seconds') or 30)),
    )
    maximum_interval_seconds = max(
        initial_interval_seconds,
        int(cast(Any, retry_values.get('maximum_interval_seconds') or initial_interval_seconds)),
    )
    maximum_attempts = max(1, int(cast(Any, retry_values.get('maximum_attempts') or 1)))
    backoff_coefficient = float(cast(Any, retry_values.get('backoff_coefficient') or 2.0))
    non_retryable_error_types = [
        str(item).strip()
        for item in list(cast(Any, retry_values.get('non_retryable_error_types') or []))
        if str(item).strip()
    ]
    return cast(
        Optional[object],
        retry_policy_cls(
            initial_interval=timedelta_factory(seconds=initial_interval_seconds),
            backoff_coefficient=backoff_coefficient,
            maximum_interval=timedelta_factory(seconds=maximum_interval_seconds),
            maximum_attempts=maximum_attempts,
            non_retryable_error_types=non_retryable_error_types or None,
        ),
    )


def build_schedule_memo(  # noqa: PLR0913
    *,
    namespace: str,
    task_queue: str,
    profile: str,
    cycle_stage: str,
    verify_mode: str,
    cycle_executor_mode: str,
    overlap_policy: str,
    job_name: str,
    schedule_id: str,
    workflow_id: str,
    workflow_name: str,
    every_minutes: int,
    execution_timeout_seconds: int,
    run_timeout_seconds: int,
    task_timeout_seconds: int,
    command: object,
    metadata: Mapping[str, object],
    temporal_contract: Mapping[str, object],
) -> Dict[str, Any]:
    """Build schedule memo metadata for workflow visibility.

    Args:
        namespace (str): Temporal namespace.
        task_queue (str): Temporal task queue.
        profile (str): Execution profile.
        cycle_stage (str): Cycle stage identifier.
        verify_mode (str): Verification mode.
        cycle_executor_mode (str): Executor mode.
        overlap_policy (str): Schedule overlap policy.
        job_name (str): Canonical job name.
        schedule_id (str): Temporal schedule identifier.
        workflow_id (str): Workflow identifier.
        workflow_name (str): Workflow type/name.
        every_minutes (int): Schedule cadence in minutes.
        execution_timeout_seconds (int): Execution timeout in seconds.
        run_timeout_seconds (int): Workflow run timeout in seconds.
        task_timeout_seconds (int): Activity task timeout in seconds.
        command (object): Command payload or sequence.
        metadata (Mapping[str, object]): Job metadata payload.
        temporal_contract (Mapping[str, object]): Resolved Temporal contract payload.

    Returns:
        Dict[str, Any]: Schedule memo payload.
    """
    if isinstance(command, (list, tuple)):
        command_parts = list(command)
    elif isinstance(command, str):
        command_parts = [command]
    else:
        command_parts = []
    normalized_command = [str(part).strip() for part in command_parts if str(part).strip()]
    command_preview = ' '.join(normalized_command[:6])
    return {
        'managed_by': 'scripts.maintenance.manage_temporal_schedules',
        'job_name': str(job_name).strip(),
        'schedule_id': str(schedule_id).strip(),
        'workflow_id': str(workflow_id).strip(),
        'workflow_name': str(workflow_name).strip(),
        'namespace': str(namespace).strip(),
        'task_queue': str(task_queue).strip(),
        'profile': str(profile).strip().lower(),
        'cycle_stage': str(cycle_stage).strip().lower(),
        'verify_mode': str(verify_mode).strip().lower(),
        'cycle_executor_mode': str(cycle_executor_mode).strip().lower(),
        'interval_minutes': max(1, int(every_minutes)),
        'overlap_policy': str(overlap_policy).strip().lower(),
        'execution_timeout_seconds': int(execution_timeout_seconds),
        'run_timeout_seconds': int(run_timeout_seconds),
        'task_timeout_seconds': int(task_timeout_seconds),
        'job_metadata': dict(metadata or {}),
        'command_preview': command_preview,
        'temporal_contract': {
            'activity_name': str(
                temporal_contract.get('activity_name') or 'di-effect.run_shell_command'
            ),
            'retry': dict(temporal_contract.get('retry') or {}),  # type: ignore[call-overload]
        },
    }


def build_static_summary(
    *,
    job_name: str,
    every_minutes: int,
    job_metadata: Mapping[str, object],
) -> str:
    """Build static workflow summary for Temporal UI.

    Args:
        job_name (str): Canonical job name.
        every_minutes (int): Schedule cadence in minutes.
        job_metadata (Mapping[str, object]): Job metadata payload.

    Returns:
        str: Static summary string for the Temporal UI.
    """
    lane = str(job_metadata.get('lane') or 'general').strip().lower() or 'general'
    purpose = str(job_metadata.get('purpose') or '').strip()
    if purpose:
        return '[{0}] {1} every {2}m - {3}'.format(lane, job_name, every_minutes, purpose)
    return '[{0}] {1} every {2}m'.format(lane, job_name, every_minutes)


def build_static_details(  # noqa: PLR0913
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
    job_metadata: Mapping[str, object],
) -> str:
    """Build static workflow details for Temporal UI.

    Args:
        job_name (str): Canonical job name.
        schedule_id (str): Temporal schedule identifier.
        workflow_name (str): Workflow type/name.
        task_queue (str): Temporal task queue.
        namespace (str): Temporal namespace.
        every_minutes (int): Schedule cadence in minutes.
        execution_timeout_seconds (int): Execution timeout in seconds.
        run_timeout_seconds (int): Workflow run timeout in seconds.
        task_timeout_seconds (int): Activity task timeout in seconds.
        overlap_policy (str): Schedule overlap policy.
        job_metadata (Mapping[str, object]): Job metadata payload.

    Returns:
        str: Static details string for the Temporal UI.
    """
    lane = str(job_metadata.get('lane') or 'general').strip().lower() or 'general'
    domain = str(job_metadata.get('domain') or '').strip().lower()
    purpose = str(job_metadata.get('purpose') or '').strip()
    fields = [
        'job={0}'.format(job_name),
        'lane={0}'.format(lane),
        'domain={0}'.format(domain or 'unknown'),
        'schedule_id={0}'.format(schedule_id),
        'workflow_name={0}'.format(workflow_name),
        'namespace={0}'.format(namespace),
        'task_queue={0}'.format(task_queue),
        'cadence_minutes={0}'.format(every_minutes),
        'execution_timeout_seconds={0}'.format(execution_timeout_seconds),
        'run_timeout_seconds={0}'.format(run_timeout_seconds),
        'task_timeout_seconds={0}'.format(task_timeout_seconds),
        'overlap_policy={0}'.format(str(overlap_policy).strip().lower()),
    ]
    if purpose:
        fields.append('purpose={0}'.format(purpose))
    return '; '.join(fields)


def build_execution_record(
    *,
    command: object,
    exit_code: int,
    started_at: str,
    finished_at: str,
    stdout: object = '',
    stderr: object = '',
    timed_out: bool = False,
    elapsed_seconds: Optional[float] = None,
    timeout_seconds: Optional[int] = None,
    context: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build the canonical Temporal command execution record.

    Args:
        command (object): Raw command payload.
        exit_code (int): Process exit code.
        started_at (str): UTC start timestamp.
        finished_at (str): UTC finish timestamp.
        stdout (object): Captured stdout payload.
        stderr (object): Captured stderr payload.
        timed_out (bool): Whether execution timed out.
        elapsed_seconds (Optional[float]): Optional elapsed duration.
        timeout_seconds (Optional[int]): Optional configured timeout.
        context (Optional[Mapping[str, object]]): Optional execution context.

    Returns:
        Dict[str, object]: Canonical execution record payload.
    """
    normalized_command = _normalize_command(command)
    failed = bool(timed_out) or int(exit_code) != 0 or not normalized_command
    record = {
        'status': 'failed' if failed else 'success',
        'judgment': 'failed' if failed else 'success',
        'reason': _execution_reason(
            command=normalized_command,
            exit_code=exit_code,
            timed_out=timed_out,
        ),
        'started_at': str(started_at or '').strip(),
        'finished_at': str(finished_at or '').strip(),
        'exit_code': int(exit_code),
        'command': normalized_command,
        'stdout': str(stdout or ''),
        'stderr': str(stderr or ''),
        'timed_out': bool(timed_out),
    }
    if elapsed_seconds is not None:
        record['elapsed_seconds'] = round(max(0.0, float(elapsed_seconds)), 3)
    if timeout_seconds is not None:
        record['activity_timeout_seconds'] = max(1, int(timeout_seconds))
    _merge_execution_context(record, context)
    return record


def build_execution_report(
    *,
    generated_at: str,
    profile: str,
    fail_fast: bool,
    records: Iterable[Mapping[str, object]],
    source: str = '',
) -> Dict[str, object]:
    """Build a canonical batch execution report from command records.

    Args:
        generated_at (str): UTC report timestamp.
        profile (str): Execution profile token.
        fail_fast (bool): Whether the run was fail-fast.
        records (Iterable[Mapping[str, object]]): Execution records.
        source (str): Optional report source token.

    Returns:
        Dict[str, object]: Canonical batch report payload.
    """
    normalized_records = [dict(row) for row in records if isinstance(row, Mapping)]
    failed = [
<<<<<<< HEAD
        row for row in normalized_records if str(row.get('status') or '').strip().lower() != 'success'
    ]
    payload = {
        'generated_at': str(generated_at or '').strip(),
        'profile': str(profile or '').strip().lower(),
        'status': 'failed' if failed else 'success',
        'judgment': 'failed' if failed else 'success',
        'reason': 'stage_failed' if failed else '',
        'ok': not failed,
        'fail_fast': bool(fail_fast),
        'records': normalized_records,
        'failed': failed,
    }
    source_token = str(source or '').strip()
    if source_token:
        payload['source'] = source_token
    return payload


def build_schedule_payload(  # noqa: PLR0913
    *,
    job_name: str,
    schedule_id: str,
    workflow_name: str,
    workflow_id: str,
    namespace: str,
    task_queue: str,
    every_minutes: int,
    profile: str,
    cycle_stage: str,
    verify_mode: str,
    cycle_executor_mode: str,
    metadata: Mapping[str, object],
    command: object,
    execution_timeout_seconds: int,
    temporal_contract: Mapping[str, object],
) -> Dict[str, object]:
    """Build the canonical static schedule payload.

    Static payloads must not embed dynamic runtime facts such as submission time.
    Those belong to runtime-emitted runtime fact rows only.
||||||| cdf0a5b61
=======
        row
        for row in normalized_records
        if str(row.get('status') or '').strip().lower() != 'success'
    ]
    payload = {
        'generated_at': str(generated_at or '').strip(),
        'profile': str(profile or '').strip().lower(),
        'status': 'failed' if failed else 'success',
        'judgment': 'failed' if failed else 'success',
        'reason': 'stage_failed' if failed else '',
        'ok': not failed,
        'fail_fast': bool(fail_fast),
        'records': normalized_records,
        'failed': failed,
    }
    source_token = str(source or '').strip()
    if source_token:
        payload['source'] = source_token
    return payload


def build_schedule_payload(  # noqa: PLR0913
    *,
    job_name: str,
    schedule_id: str,
    workflow_name: str,
    workflow_id: str,
    namespace: str,
    task_queue: str,
    every_minutes: int,
    profile: str,
    cycle_stage: str,
    verify_mode: str,
    cycle_executor_mode: str,
    metadata: Mapping[str, object],
    command: object,
    execution_timeout_seconds: int,
    temporal_contract: Mapping[str, object],
) -> Dict[str, object]:
    """Build the canonical static schedule payload.

<<<<<<< HEAD
    Static payloads must not embed dynamic runtime facts such as submission time. Those belong to
    runtime-emitted runtime fact rows only.
||||||| cdf0a5b61
=======
    Static payloads must not embed dynamic runtime facts such as submission time.
    Those belong to runtime-emitted runtime fact rows only.
>>>>>>> dev
>>>>>>> dev
    """
    normalized_job = normalize_job_name(job_name)
    normalized_command = _normalize_command(command)
    return {
        'job_name': normalized_job,
        'schedule_id': str(schedule_id).strip(),
        'workflow_name': str(workflow_name).strip(),
        'workflow_id': str(workflow_id).strip(),
        'namespace': str(namespace).strip(),
        'task_queue': str(task_queue).strip(),
        'interval_minutes': max(1, int(every_minutes)),
        'profile': str(profile).strip().lower(),
        'cycle_stage': str(cycle_stage).strip().lower(),
        'verify_mode': str(verify_mode).strip().lower(),
        'cycle_executor_mode': str(cycle_executor_mode).strip().lower(),
        'job_metadata': dict(metadata or {}),
        'command': normalized_command,
        'source_command': list(normalized_command),
        'source_status': 'scheduled_execution',
        'activity_timeout_seconds': max(1, int(execution_timeout_seconds)),
        'temporal_contract': dict(temporal_contract or {}),
    }


def build_runtime_fact_record(
    *,
    payload: Mapping[str, object],
    result: Optional[Mapping[str, object]] = None,
    workflow_id: str = '',
    run_id: str = '',
    workflow_status: str = '',
) -> Dict[str, object]:
    """Build one runtime fact row from schedule payload and execution result."""
    result_mapping = dict(result or {})
    payload_mapping = dict(payload or {})
    normalized_job = normalize_job_name(payload_mapping.get('job_name'))
    resolved_workflow_id = str(
        workflow_id or payload_mapping.get('workflow_id') or result_mapping.get('workflow_id') or ''
    ).strip()
    resolved_run_id = str(
        run_id or payload_mapping.get('run_id') or result_mapping.get('run_id') or ''
    ).strip()
    runtime_fact_submitted_at = str(
        result_mapping.get('started_at')
        or result_mapping.get('finished_at')
        or payload_mapping.get('runtime_fact_submitted_at')
        or payload_mapping.get('submitted_at')
        or ''
    ).strip()
    runtime_fact_submitted = bool(resolved_workflow_id and runtime_fact_submitted_at)
    runtime_fact_reason = ''
    if not runtime_fact_submitted:
        runtime_fact_reason = 'workflow_id_missing'
    resolved_workflow_status = str(
        workflow_status or result_mapping.get('workflow_status') or ''
    ).strip()
    return {
        'job_name': normalized_job,
        'source_job_name': normalized_job,
        'schedule_id': str(payload_mapping.get('schedule_id') or '').strip(),
        'workflow_name': str(payload_mapping.get('workflow_name') or '').strip(),
        'workflow_id': resolved_workflow_id,
        'run_id': resolved_run_id,
        'namespace': str(payload_mapping.get('namespace') or '').strip(),
        'task_queue': str(payload_mapping.get('task_queue') or '').strip(),
        'profile': str(payload_mapping.get('profile') or '').strip().lower(),
        'cycle_stage': str(payload_mapping.get('cycle_stage') or '').strip().lower(),
        'verify_mode': str(payload_mapping.get('verify_mode') or '').strip().lower(),
        'cycle_executor_mode': str(payload_mapping.get('cycle_executor_mode') or '')
        .strip()
        .lower(),
        'source_status': str(payload_mapping.get('source_status') or 'scheduled_execution').strip(),
        'started_at': str(result_mapping.get('started_at') or '').strip(),
        'finished_at': str(result_mapping.get('finished_at') or '').strip(),
        'status': str(result_mapping.get('status') or '').strip(),
        'reason': str(result_mapping.get('reason') or '').strip(),
        'exit_code': int(result_mapping.get('exit_code', 0) or 0),
        'runtime_fact_submitted': runtime_fact_submitted,
        'runtime_fact_reason': runtime_fact_reason,
        'runtime_fact_submitted_at': runtime_fact_submitted_at,
        'workflow_status': resolved_workflow_status,
    }


def load_runtime_fact_rows(
    *,
    path: Path,
    max_rows: int,
    read_lines_fn: Any,
) -> List[Dict[str, object]]:
    """Load runtime fact JSONL rows with one shared contract parser.

    Args:
        path (Path): JSONL runtime fact path.
        max_rows (int): Maximum retained tail rows.
        read_lines_fn (Any): Text line reader compatible with ``read_lines``.

    Returns:
        List[Dict[str, object]]: Parsed mapping rows.
    """
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    try:
        for line in read_lines_fn(path, encoding='utf-8'):
            payload = _parse_json_mapping(line)
            if payload:
                rows.append(payload)
    except OSError:
        return []
    if len(rows) <= int(max_rows):
        return rows
    return rows[-int(max_rows) :]


def normalize_runtime_fact_row(row: object) -> Dict[str, object]:
    """Normalize one runtime fact row into canonical Temporal runtime fact fields."""
    payload = dict(row) if isinstance(row, Mapping) else {}
    if _is_temporal_chronicle_execution_row(payload):
        return _normalize_temporal_chronicle_runtime_fact_row(payload)
    runtime_fact = payload.get('runtime_fact')
    runtime_fact_payload = dict(runtime_fact) if isinstance(runtime_fact, Mapping) else {}
    workflow_id = str(
        payload.get('workflow_id') or runtime_fact_payload.get('workflow_id') or ''
    ).strip()
    workflow_status = str(
        payload.get('workflow_status') or runtime_fact_payload.get('workflow_status') or ''
    ).strip()
    submitted_at = str(
        payload.get('runtime_fact_submitted_at')
        or runtime_fact_payload.get('submitted_at')
        or payload.get('submitted_at')
        or ''
    ).strip()
    runtime_fact_value = payload.get('runtime_fact_submitted')
    if runtime_fact_value in (None, ''):
        runtime_fact_value = runtime_fact_payload.get('submitted')
    submitted = _runtime_fact_submitted(
        runtime_fact_value=runtime_fact_value,
        workflow_id=workflow_id,
        submitted_at=submitted_at,
    )
    reason = str(
        payload.get('runtime_fact_reason')
        or runtime_fact_payload.get('reason')
        or payload.get('reason')
        or ('unknown' if not submitted and payload else '')
    ).strip()
    job_name = normalize_job_name(
        payload.get('source_job_name')
        or payload.get('job_name')
        or payload.get('source_job')
        or payload.get('name')
        or runtime_fact_payload.get('job_name')
    )
    return {
        'submitted': submitted,
        'reason': reason if not submitted else '',
        'workflow_id': workflow_id,
        'workflow_status': workflow_status,
        'job_name': job_name,
        'source_job_name': job_name,
        'source_status': str(payload.get('source_status') or '').strip(),
        'submitted_at': submitted_at,
    }


def runtime_fact_row_timestamp(row: object) -> Optional[datetime]:
    """Return the best UTC timestamp available from one runtime fact row."""
    payload = dict(row) if isinstance(row, Mapping) else {}
    normalized = normalize_runtime_fact_row(payload)
    candidates = (
        payload.get('finished_at'),
        payload.get('started_at'),
        normalized.get('submitted_at'),
        payload.get('recorded_at_utc'),
        payload.get('generated_at_utc'),
        payload.get('generated_at'),
        payload.get('created_at'),
    )
    for raw in candidates:
        parsed = _parse_utc_timestamp(raw)
        if parsed is not None:
            return parsed
    return None


def build_retryable_failure_exception(
    *,
    result: object,
    application_error_cls: Optional[Any] = None,
    retryable_reasons: Optional[Collection[str]] = None,
) -> Optional[BaseException]:
    """Build retryable workflow exception for transient command failures.

    Args:
        result (object): Workflow execution result payload.
        application_error_cls (Optional[Any]): Optional Temporal application error class.
        retryable_reasons (Optional[Collection[str]]): Allowed retryable failure reasons.

    Returns:
        Optional[BaseException]: Retryable exception instance, or None when not applicable.
    """
    if not isinstance(result, dict):
        return None
    result_values = cast(Dict[str, object], result)
    if str(result_values.get('status') or '').strip().lower() != 'failed':
        return None
    reason = str(result_values.get('reason') or '').strip().lower()
    allowed = set(retryable_reasons or DEFAULT_RETRYABLE_REASONS)
    if reason not in allowed:
        return None
    message = 'retryable workflow failure: reason={0}'.format(reason or 'unknown')
    if application_error_cls is not None:
        exc: BaseException = application_error_cls(
            message,
            type='RetryableCommandFailure',
            non_retryable=False,
        )
        return exc
    return RuntimeError(message)


def _normalize_command(command: object) -> List[str]:
    """Normalize one command payload to argv form."""
    if isinstance(command, str):
        token = command.strip()
        return [token] if token else []
    if not isinstance(command, (list, tuple)):
        return []
    rows: List[str] = []
    for item in command:
        token = str(item or '').strip()
        if token:
            rows.append(token)
    return rows


def _execution_reason(*, command: List[str], exit_code: int, timed_out: bool) -> str:
    """Resolve the canonical execution failure reason."""
    if not command:
        return 'command_missing'
    if timed_out:
        return 'command_timed_out'
    if int(exit_code) != 0:
        return 'command_failed'
    return ''


def _merge_execution_context(
    record: Dict[str, object],
    context: Optional[Mapping[str, object]],
) -> None:
    """Copy whitelisted execution context fields into one record."""
    if not isinstance(context, Mapping):
        return
    for key in _EXECUTION_CONTEXT_FIELDS:
        raw = context.get(key)
        if key == 'job_name':
            job_name = normalize_job_name(raw)
            if not job_name:
                continue
            record['job_name'] = job_name
            record['source_job_name'] = job_name
            continue
        token = str(raw or '').strip()
        if token:
            record[key] = token


def _parse_json_mapping(raw: object) -> Dict[str, object]:
    """Parse one JSON text line into a mapping when possible."""
    text = str(raw or '').strip()
    if not text:
        return {}
    try:
        payload = json.loads(text)
    except ValueError:
        return {}
    return dict(payload) if isinstance(payload, Mapping) else {}


def _runtime_fact_submitted(
    *,
    runtime_fact_value: object,
    workflow_id: str,
    submitted_at: str,
) -> bool:
    """Resolve whether one row represents a submitted runtime fact."""
    if isinstance(runtime_fact_value, bool):
        return runtime_fact_value
    token = str(runtime_fact_value or '').strip().lower()
    if token in {'1', 'true', 'yes', 'on'}:
        return True
    if token in {'0', 'false', 'no', 'off'}:
        return False
    return bool(workflow_id) and bool(str(submitted_at).strip())


def _is_temporal_chronicle_execution_row(payload: Mapping[str, object]) -> bool:
    """Return whether one row is a Temporal execution chronicle event."""
    if str(payload.get('type') or '').strip() != 'kernel.chronicle':
        return False
    if str(payload.get('entry_kind') or '').strip() != 'run':
        return False
    runtime = str(payload.get('runtime') or '').strip()
    if runtime:
        return runtime == 'temporal'
    nested_payload = payload.get('payload')
    if not isinstance(nested_payload, Mapping):
        return False
    return str(nested_payload.get('runtime') or '').strip() == 'temporal'


def _normalize_temporal_chronicle_runtime_fact_row(
    payload: Mapping[str, object],
) -> Dict[str, object]:
    """Normalize one Temporal chronicle run event into runtime fact shape."""
    nested_payload = payload.get('payload')
    payload_mapping = dict(nested_payload) if isinstance(nested_payload, Mapping) else {}
    runtime_fact = payload_mapping.get('runtime_fact')
    runtime_fact_payload = dict(runtime_fact) if isinstance(runtime_fact, Mapping) else {}
    workflow_id = str(
        payload.get('workflow_id') or payload_mapping.get('workflow_id') or ''
    ).strip()
    workflow_status = str(
        payload.get('workflow_status')
        or payload_mapping.get('workflow_status')
        or runtime_fact_payload.get('workflow_status')
        or ''
    ).strip()
    submitted_at = str(
        payload.get('runtime_fact_submitted_at')
        or payload_mapping.get('runtime_fact_submitted_at')
        or runtime_fact_payload.get('submitted_at')
        or payload_mapping.get('submitted_at')
        or ''
    ).strip()
    runtime_fact_value = payload.get('runtime_fact_submitted')
    if runtime_fact_value in (None, ''):
        runtime_fact_value = payload_mapping.get('runtime_fact_submitted')
    if runtime_fact_value in (None, ''):
        runtime_fact_value = runtime_fact_payload.get('submitted')
    submitted = _runtime_fact_submitted(
        runtime_fact_value=runtime_fact_value,
        workflow_id=workflow_id,
        submitted_at=submitted_at,
    )
    runtime_fact_reason = str(
        payload.get('runtime_fact_reason')
        or payload_mapping.get('runtime_fact_reason')
        or runtime_fact_payload.get('reason')
        or ''
    ).strip()
    job_name = normalize_job_name(
        payload.get('job_name')
        or payload_mapping.get('job_name')
        or payload.get('source_job_name')
        or payload_mapping.get('source_job_name')
    )
    source_status = str(
        payload.get('source_status') or payload_mapping.get('source_status') or ''
    ).strip()
    return {
        'submitted': submitted,
        'reason': runtime_fact_reason if not submitted else '',
        'workflow_id': workflow_id,
        'workflow_status': workflow_status,
        'job_name': job_name,
        'source_job_name': job_name,
        'source_status': source_status,
        'submitted_at': submitted_at,
    }


def _parse_utc_timestamp(raw: object) -> Optional[datetime]:
    """Parse an ISO8601 timestamp into aware UTC datetime."""
    value = str(raw or '').strip()
    if not value:
        return None
    try:
        if value.endswith('Z'):
            return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        parsed = datetime_fromisoformat(value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None

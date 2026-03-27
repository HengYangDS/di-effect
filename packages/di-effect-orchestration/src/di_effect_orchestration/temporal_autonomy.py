"""Temporal autonomy contract helpers.

Responsibility: Centralize job contracts and retry semantics for Temporal orchestration.
Usage: Import these helpers from schedule management and Temporal worker scripts.
Boundary: Pure contract logic only; no Temporal client calls or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Collection
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import cast

# ============================================================================
# Exports
# ============================================================================

__all__ = [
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
    'normalize_job_name',
    'normalize_job_names',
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

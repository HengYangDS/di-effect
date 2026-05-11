"""Temporal worker contract helpers.

Responsibility: resolve Temporal contract defaults and transient retryable failure semantics.
Usage: imported by Temporal schedule execution and governance helpers.
Boundary: contract logic only; no schedule payload shaping or runtime-fact parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Collection
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_core.normalize.numbers import normalize_float
from di_effect_core.normalize.numbers import normalize_int

from .naming import normalize_job_name
from .registry import JOB_TEMPORAL_CONTRACTS

# ============================================================================
# Types and Constants
# ============================================================================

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


def resolve_job_temporal_contract(
    *,
    job_name: str,
    execution_timeout_seconds: int,
    default_contracts: Optional[Mapping[str, Mapping[str, Any]]] = None,
) -> Dict[str, object]:
    """Resolve per-job Temporal contract defaults."""
    contract_map = default_contracts if default_contracts is not None else JOB_TEMPORAL_CONTRACTS
    normalized_job = normalize_job_name(job_name)
    base = _mapping_payload(contract_map.get(normalized_job))
    retry = _mapping_payload(base.get('retry'))
    configured_activity_timeout_seconds = max(
        0,
        normalize_int(base.get('activity_timeout_seconds'), default=0),
    )
    activity_timeout_seconds = max(
        1,
        configured_activity_timeout_seconds or int(execution_timeout_seconds),
    )
    run_padding_seconds = max(
        0,
        normalize_int(base.get('run_timeout_padding_seconds'), default=0),
    )
    configured_workflow_execution_timeout_seconds = max(
        0,
        normalize_int(base.get('workflow_execution_timeout_seconds'), default=0),
    )
    configured_run_timeout_seconds = max(
        0,
        normalize_int(base.get('run_timeout_seconds'), default=0),
    )
    task_timeout_seconds = normalize_int(base.get('task_timeout_seconds'), default=0)
    if task_timeout_seconds <= 0:
        task_timeout_seconds = min(120, max(30, int(activity_timeout_seconds)))
    workflow_execution_timeout_seconds = max(
        activity_timeout_seconds,
        configured_workflow_execution_timeout_seconds,
        configured_run_timeout_seconds,
        activity_timeout_seconds + run_padding_seconds,
    )
    run_timeout_seconds = max(
        30,
        min(
            workflow_execution_timeout_seconds,
            configured_run_timeout_seconds or workflow_execution_timeout_seconds,
        ),
    )
    return {
        'activity_name': str(base.get('activity_name') or 'di-effect.run_shell_command'),
        'activity_timeout_seconds': activity_timeout_seconds,
        'retry': {
            'initial_interval_seconds': max(
                1,
                normalize_int(retry.get('initial_interval_seconds'), default=30),
            ),
            'backoff_coefficient': normalize_float(
                retry.get('backoff_coefficient'),
                default=2.0,
            ),
            'maximum_interval_seconds': max(
                1,
                normalize_int(
                    retry.get('maximum_interval_seconds'),
                    default=max(60, int(activity_timeout_seconds // 2)),
                ),
            ),
            'maximum_attempts': max(
                1,
                normalize_int(retry.get('maximum_attempts'), default=1),
            ),
            'non_retryable_error_types': [
                str(item).strip()
                for item in _object_list(retry.get('non_retryable_error_types'))
                if str(item).strip()
            ],
        },
        'workflow_execution_timeout_seconds': workflow_execution_timeout_seconds,
        'run_timeout_seconds': run_timeout_seconds,
        'task_timeout_seconds': max(1, int(task_timeout_seconds)),
        'workflow_idle_timeout_seconds': max(
            0,
            normalize_int(base.get('workflow_idle_timeout_seconds'), default=0),
        ),
        'workflow_max_lanes_per_run': max(
            0,
            normalize_int(base.get('workflow_max_lanes_per_run'), default=0),
        ),
    }


def build_retry_policy(
    *,
    temporal_contract: Mapping[str, object],
    retry_policy_cls: Optional[Callable[..., object]],
    timedelta_factory: Callable[..., object],
) -> Optional[object]:
    """Build Temporal retry policy from resolved contract."""
    if retry_policy_cls is None:
        return None
    retry = temporal_contract.get('retry')
    if not isinstance(retry, dict):
        return None
    retry_values = cast(Dict[str, object], retry)
    initial_interval_seconds = max(
        1, int(cast(Any, retry_values.get('initial_interval_seconds') or 30))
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
    return retry_policy_cls(
        initial_interval=timedelta_factory(seconds=initial_interval_seconds),
        backoff_coefficient=backoff_coefficient,
        maximum_interval=timedelta_factory(seconds=maximum_interval_seconds),
        maximum_attempts=maximum_attempts,
        non_retryable_error_types=non_retryable_error_types or None,
    )


def build_retryable_failure_exception(
    *,
    result: object,
    application_error_cls: Optional[Callable[..., BaseException]] = None,
    retryable_reasons: Optional[Collection[str]] = None,
) -> Optional[BaseException]:
    """Build retryable workflow exception for transient command failures."""
    if not isinstance(result, dict):
        return None
    result_values = cast(Dict[str, object], result)
    if str(result_values.get('status') or '').strip().lower() != 'failed':
        return None
    reason = str(result_values.get('reason') or '').strip().lower()
    allowed = set(retryable_reasons or DEFAULT_RETRYABLE_REASONS)
    if reason not in allowed:
        return None
    message = 'retryable workflow failure: reason={}'.format(reason or 'unknown')
    if application_error_cls is not None:
        exc: BaseException = application_error_cls(
            message,
            type='RetryableCommandFailure',
            non_retryable=False,
        )
        return exc
    return RuntimeError(message)


# ============================================================================
# Private Helpers
# ============================================================================


def _mapping_payload(value: object) -> Dict[str, object]:
    if not isinstance(value, Mapping):
        return {}
    return {str(key): item for key, item in value.items()}


def _object_list(value: object) -> list:
    return list(value) if isinstance(value, list) else []

"""Remote CI skill evidence parsing.

Responsibility: parse bounded remote CI runtime observations for skill evidence.
Usage: called by skill opportunity evidence mining.
Boundary: structured JSONL parsing only; no provider API calls or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from datetime import UTC
from datetime import datetime
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document

# ============================================================================
# Types and Constants
# ============================================================================

CI_RUNTIME_PARITY_SKILL = 'di-effect-ci-runtime-parity-diagnosis'
REMOTE_CI_PIPELINE_EVIDENCE_PATHS = frozenset(('var/evidence/ci/remote-pipelines.events.jsonl',))
_REMOTE_CI_PIPELINE_EVENTS = frozenset(
    (
        'remote_ci_pipeline',
        'remote_ci_pipeline_observation',
        'remote_ci_job',
        'remote_ci_job_observation',
        'remote_pipeline_observation',
        'gitlab_pipeline',
        'gitlab_job',
        'github_workflow_run',
    )
)
_REMOTE_CI_PROVIDERS = frozenset(('gitlab', 'github'))
_REMOTE_CI_STUCK_STATUSES = frozenset(('created', 'waiting_for_resource'))
_REMOTE_CI_STUCK_STATUS_MIN_SECONDS = 300.0
_REMOTE_CI_OBSERVED_AT_KEYS = ('observed_at', 'checked_at', 'detected_at')
_REMOTE_CI_SCHEDULER_RESIDUAL_BOOL_KEYS = frozenset(
    (
        'scheduler_residual',
        'manual_retry_required',
        'retry_required',
        'retry_attempted',
        'job_assignment_stalled',
        'job_assignment_residual',
        'runner_assignment_missing',
    )
)
_REMOTE_CI_RUNTIME_RESIDUAL_BOOL_KEYS = frozenset(
    (
        'runtime_residual',
        'dependency_residual',
        'dependency_fetch_residual',
        'external_dependency_residual',
        'network_residual',
    )
)
_REMOTE_CI_RUNTIME_RESIDUAL_CATEGORIES = frozenset(
    (
        'apt_fetch',
        'dependency_fetch',
        'external_dependency',
        'mcp_smoke_timeout',
        'network_timeout',
        'package_fetch',
        'package_install',
        'pypi_timeout',
        'runner_resource_pressure',
    )
)

# ============================================================================
# Public API
# ============================================================================


def is_remote_ci_pipeline_evidence_file(rel_source: str) -> bool:
    """Return whether a repo-relative path is the remote CI evidence JSONL file."""
    return rel_source in REMOTE_CI_PIPELINE_EVIDENCE_PATHS


def remote_ci_unresolved_runtime_residual_detail(text: str) -> str | None:
    """Return source detail when no later parseable remote CI row clears the residual."""
    if not text:
        return None
    unresolved_runtime_residual_detail = None
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            payload = parse_json_document(line)
        except ValueError:
            continue
        if not isinstance(payload, Mapping):
            continue
        payload_mapping = cast(Mapping[object, object], payload)
        if not _is_remote_ci_pipeline_payload(payload_mapping):
            continue
        if _has_remote_ci_runtime_residual(payload_mapping):
            unresolved_runtime_residual_detail = _remote_ci_residual_detail(
                payload_mapping,
                kind='runtime',
            )
        elif _has_remote_ci_scheduler_residual(payload_mapping):
            unresolved_runtime_residual_detail = _remote_ci_residual_detail(
                payload_mapping,
                kind='scheduler',
            )
        else:
            unresolved_runtime_residual_detail = None
    return unresolved_runtime_residual_detail


# ============================================================================
# Private Helpers
# ============================================================================


def _is_remote_ci_pipeline_payload(payload: Mapping[object, object]) -> bool:
    event = _lowered_payload_text(payload, 'event')
    provider = _lowered_payload_text(payload, 'provider')
    if event in _REMOTE_CI_PIPELINE_EVENTS:
        return True
    return provider in _REMOTE_CI_PROVIDERS and any(
        key in payload for key in ('pipeline_id', 'run_id', 'workflow_run_id', 'job_id')
    )


def _has_remote_ci_scheduler_residual(payload: Mapping[object, object]) -> bool:
    if any(_payload_bool(payload, key) for key in _REMOTE_CI_SCHEDULER_RESIDUAL_BOOL_KEYS):
        return True
    status = _remote_ci_status(payload)
    if status not in _REMOTE_CI_STUCK_STATUSES:
        return False
    if any(_payload_bool(payload, key) for key in ('stuck', 'stalled')):
        return True
    return _remote_ci_stuck_age_seconds(payload) >= _REMOTE_CI_STUCK_STATUS_MIN_SECONDS


def _has_remote_ci_runtime_residual(payload: Mapping[object, object]) -> bool:
    if _remote_ci_status(payload) not in {'failed', 'failure'}:
        return False
    if any(_payload_bool(payload, key) for key in _REMOTE_CI_RUNTIME_RESIDUAL_BOOL_KEYS):
        return True
    category = _lowered_payload_text(payload, 'failure_category')
    if category in _REMOTE_CI_RUNTIME_RESIDUAL_CATEGORIES:
        return True
    issue = _lowered_payload_text(payload, 'issue')
    return issue in _REMOTE_CI_RUNTIME_RESIDUAL_CATEGORIES


def _remote_ci_residual_detail(payload: Mapping[object, object], *, kind: str) -> str:
    detail_parts = []
    for label, key in (
        ('provider', 'provider'),
        ('pipeline_id', 'pipeline_id'),
        ('job_id', 'job_id'),
        ('job_name', 'job_name'),
        ('stage', 'stage'),
        ('run_id', 'run_id'),
        ('ref', 'ref'),
        ('status', 'status'),
        ('pipeline_status', 'pipeline_status'),
        ('failure_category', 'failure_category'),
        ('dependency_source', 'dependency_source'),
        ('failure_pattern', 'failure_pattern'),
        ('manual_retry_required', 'manual_retry_required'),
        ('retry_required', 'retry_required'),
        ('retry_attempted', 'retry_attempted'),
        ('job_assignment_stalled', 'job_assignment_stalled'),
        ('job_assignment_residual', 'job_assignment_residual'),
        ('runner_assignment_missing', 'runner_assignment_missing'),
        ('job_count', 'job_count'),
        ('created_job_count', 'created_job_count'),
        ('null_runner_job_count', 'null_runner_job_count'),
        ('null_queued_duration_job_count', 'null_queued_duration_job_count'),
        ('tag_count', 'tag_count'),
        ('tag_list', 'tag_list'),
        ('tags_missing', 'tags_missing'),
        ('resource_group', 'resource_group'),
        ('resource_group_missing', 'resource_group_missing'),
        ('runner_id', 'runner_id'),
        ('runner_status', 'runner_status'),
        ('runner_online', 'runner_online'),
        ('runner_idle', 'runner_idle'),
        ('emulator_proof', 'emulator_proof'),
        ('emulator_status', 'emulator_status'),
        ('stuck_seconds', 'stuck_seconds'),
        ('age_seconds', 'age_seconds'),
        ('recovery_action', 'recovery_action'),
        ('recovered_status', 'recovered_status'),
    ):
        value = payload.get(key)
        if value is None or str(value).strip() == '':
            continue
        detail_parts.append(f'{label}={value}')
    if not any(key in payload for key in ('age_seconds', 'stuck_seconds')):
        derived_age_seconds = _remote_ci_derived_age_seconds(payload)
        if derived_age_seconds > 0:
            detail_parts.append(f'age_seconds={_format_seconds(derived_age_seconds)}')
    sha = str(payload.get('sha') or '').strip()
    if sha:
        detail_parts.append(f'sha={sha[:12]}')
    log_excerpt = str(payload.get('log_excerpt') or '').strip()
    if log_excerpt:
        detail_parts.append(f'log_excerpt={_compact_detail(log_excerpt)}')
    if not detail_parts:
        return f'remote_ci_{kind}_residual'
    return 'remote_ci_{}_residual: {}'.format(kind, '; '.join(detail_parts))


def _remote_ci_status(payload: Mapping[object, object]) -> str:
    return _lowered_payload_text(payload, 'status') or _lowered_payload_text(
        payload,
        'pipeline_status',
    )


def _lowered_payload_text(payload: Mapping[object, object], key: str) -> str:
    return str(payload.get(key) or '').strip().lower()


def _payload_bool(payload: Mapping[object, object], key: str) -> bool:
    value = payload.get(key)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {'1', 'true', 'yes', 'y'}
    return False


def _payload_float(payload: Mapping[object, object], key: str) -> float:
    value = payload.get(key)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return 0.0
    return 0.0


def _remote_ci_stuck_age_seconds(payload: Mapping[object, object]) -> float:
    return max(
        _payload_float(payload, 'age_seconds'),
        _payload_float(payload, 'stuck_seconds'),
        _remote_ci_derived_age_seconds(payload),
    )


def _remote_ci_derived_age_seconds(payload: Mapping[object, object]) -> float:
    created_at = _payload_datetime(payload, 'created_at')
    observed_at = _payload_observed_datetime(payload)
    if created_at is None or observed_at is None:
        return 0.0
    return max((observed_at - created_at).total_seconds(), 0.0)


def _payload_observed_datetime(payload: Mapping[object, object]) -> datetime | None:
    for key in _REMOTE_CI_OBSERVED_AT_KEYS:
        value = _payload_datetime(payload, key)
        if value is not None:
            return value
    return None


def _payload_datetime(payload: Mapping[object, object], key: str) -> datetime | None:
    value = str(payload.get(key) or '').strip()
    if not value:
        return None
    if value.endswith('Z'):
        value = f'{value[:-1]}+00:00'
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _format_seconds(value: float) -> str:
    if value.is_integer():
        return str(int(value))
    return f'{value:.3f}'.rstrip('0').rstrip('.')


def _compact_detail(value: str, *, limit: int = 120) -> str:
    text = ' '.join(str(value).split())
    if len(text) <= limit:
        return text
    return f'{text[: limit - 3]}...'

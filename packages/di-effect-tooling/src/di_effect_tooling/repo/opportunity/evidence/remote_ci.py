"""Remote CI skill evidence parsing.

Responsibility: parse bounded remote CI scheduler observations for skill evidence.
Usage: called by skill opportunity evidence mining.
Boundary: structured JSONL parsing only; no provider API calls or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Mapping
from datetime import UTC
from datetime import datetime

# ============================================================================
# Types and Constants
# ============================================================================

CI_RUNTIME_PARITY_SKILL = 'di-effect-ci-runtime-parity-diagnosis'
REMOTE_CI_PIPELINE_EVIDENCE_PATHS = frozenset(('var/evidence/ci/remote-pipelines.events.jsonl',))
_REMOTE_CI_PIPELINE_EVENTS = frozenset(
    (
        'remote_ci_pipeline',
        'remote_ci_pipeline_observation',
        'remote_pipeline_observation',
        'gitlab_pipeline',
        'github_workflow_run',
    )
)
_REMOTE_CI_PROVIDERS = frozenset(('gitlab', 'github'))
_REMOTE_CI_STUCK_STATUSES = frozenset(('created', 'waiting_for_resource'))
_REMOTE_CI_STUCK_STATUS_MIN_SECONDS = 300.0
_REMOTE_CI_OBSERVED_AT_KEYS = ('observed_at', 'checked_at', 'detected_at')

# ============================================================================
# Public API
# ============================================================================


def is_remote_ci_pipeline_evidence_file(rel_source: str) -> bool:
    """Return whether a repo-relative path is the remote CI evidence JSONL file."""
    return rel_source in REMOTE_CI_PIPELINE_EVIDENCE_PATHS


def remote_ci_unresolved_scheduler_residual_detail(text: str) -> str | None:
    """Return source detail when no later parseable remote CI row clears the residual."""
    if not text:
        return None
    unresolved_scheduler_residual_detail = None
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except ValueError:
            continue
        if not isinstance(payload, Mapping) or not _is_remote_ci_pipeline_payload(payload):
            continue
        if _has_remote_ci_scheduler_residual(payload):
            unresolved_scheduler_residual_detail = _remote_ci_scheduler_residual_detail(payload)
        else:
            unresolved_scheduler_residual_detail = None
    return unresolved_scheduler_residual_detail


# ============================================================================
# Private Helpers
# ============================================================================


def _is_remote_ci_pipeline_payload(payload: Mapping[object, object]) -> bool:
    event = _lowered_payload_text(payload, 'event')
    provider = _lowered_payload_text(payload, 'provider')
    if event in _REMOTE_CI_PIPELINE_EVENTS:
        return True
    return provider in _REMOTE_CI_PROVIDERS and any(
        key in payload for key in ('pipeline_id', 'run_id', 'workflow_run_id')
    )


def _has_remote_ci_scheduler_residual(payload: Mapping[object, object]) -> bool:
    if any(
        _payload_bool(payload, key)
        for key in (
            'scheduler_residual',
            'manual_retry_required',
            'retry_required',
            'retry_attempted',
        )
    ):
        return True
    status = _remote_ci_status(payload)
    if status not in _REMOTE_CI_STUCK_STATUSES:
        return False
    if any(_payload_bool(payload, key) for key in ('stuck', 'stalled')):
        return True
    return _remote_ci_stuck_age_seconds(payload) >= _REMOTE_CI_STUCK_STATUS_MIN_SECONDS


def _remote_ci_scheduler_residual_detail(payload: Mapping[object, object]) -> str:
    detail_parts = []
    for label, key in (
        ('provider', 'provider'),
        ('pipeline_id', 'pipeline_id'),
        ('run_id', 'run_id'),
        ('ref', 'ref'),
        ('status', 'status'),
        ('pipeline_status', 'pipeline_status'),
        ('manual_retry_required', 'manual_retry_required'),
        ('retry_required', 'retry_required'),
        ('retry_attempted', 'retry_attempted'),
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
    if not detail_parts:
        return 'remote_ci_scheduler_residual'
    return 'remote_ci_scheduler_residual: {}'.format('; '.join(detail_parts))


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

"""Temporal trigger helpers.

Responsibility: normalize invocation triggers and resolve per-job trigger policy payloads.
Usage: imported by schedules, rollout control, and temporal worker helpers.
Boundary: trigger semantics only; no runtime-fact IO or Temporal retry construction.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_orchestration.workers.temporal.naming import normalize_job_name
from di_effect_orchestration.workers.temporal.registry import DEFAULT_PERIODIC_JOB_NAMES
from di_effect_orchestration.workers.temporal.registry import JOB_TRIGGER_POLICIES

# ============================================================================
# Types and Constants
# ============================================================================

_VALID_PRIMARY_TRIGGERS = frozenset({'event', 'periodic', 'manual', 'hybrid'})
_VALID_PERIODIC_ROLES = frozenset({'reconcile', 'batch', 'maintenance', 'polling', 'none'})
_VALID_INVOCATION_TRIGGERS = frozenset({'event', 'periodic', 'manual'})
_INVOCATION_TRIGGER_ALIASES = {
    'schedule': 'periodic',
    'scheduled': 'periodic',
    'cli': 'manual',
    'human': 'manual',
}

# ============================================================================
# Public API
# ============================================================================


def normalize_invocation_trigger(raw: object) -> str:
    """Normalize one concrete invocation trigger token."""
    token = str(raw or '').strip().lower().replace('-', '_')
    token = _INVOCATION_TRIGGER_ALIASES.get(token, token)
    if token not in _VALID_INVOCATION_TRIGGERS:
        return 'manual'
    return token


def is_supported_invocation_trigger(raw: object) -> bool:
    """Return whether one raw invocation trigger token is explicitly supported."""
    token = str(raw or '').strip().lower().replace('-', '_')
    if not token:
        return False
    token = _INVOCATION_TRIGGER_ALIASES.get(token, token)
    return token in _VALID_INVOCATION_TRIGGERS


def build_invocation_context(
    *,
    invocation_trigger: object,
    invocation_reason: object = '',
) -> Dict[str, str]:
    """Build one normalized concrete invocation context payload."""
    normalized_invocation_trigger = normalize_invocation_trigger(invocation_trigger)
    normalized_invocation_reason = str(invocation_reason or '').strip().lower()
    if not normalized_invocation_reason:
        if normalized_invocation_trigger == 'event':
            normalized_invocation_reason = 'event_response'
        elif normalized_invocation_trigger == 'periodic':
            normalized_invocation_reason = 'scheduled_execution'
        else:
            normalized_invocation_reason = 'manual_invocation'
    return {
        'invocation_trigger': normalized_invocation_trigger,
        'invocation_reason': normalized_invocation_reason,
    }


def build_trigger_policy(
    *,
    primary_trigger: object,
    periodic_role: object = 'none',
    supports_periodic_schedule: Optional[object] = None,
    periodic_justification: object = '',
) -> Dict[str, object]:
    """Build one normalized trigger policy payload."""
    normalized_primary_trigger = str(primary_trigger or '').strip().lower()
    if normalized_primary_trigger not in _VALID_PRIMARY_TRIGGERS:
        normalized_primary_trigger = 'manual'
    normalized_periodic_role = str(periodic_role or '').strip().lower()
    if normalized_periodic_role not in _VALID_PERIODIC_ROLES:
        normalized_periodic_role = 'batch' if normalized_primary_trigger == 'periodic' else 'none'
    resolved_supports_periodic_schedule = (
        bool(supports_periodic_schedule)
        if supports_periodic_schedule is not None
        else normalized_primary_trigger in {'periodic', 'hybrid'}
        and normalized_periodic_role != 'none'
    )
    if not resolved_supports_periodic_schedule:
        normalized_periodic_role = 'none'
    normalized_periodic_justification = str(periodic_justification or '').strip().lower()
    if not normalized_periodic_justification:
        if normalized_primary_trigger == 'event':
            normalized_periodic_justification = 'event_primary_no_schedule'
        elif normalized_periodic_role == 'reconcile':
            normalized_periodic_justification = 'event_gap_reconcile'
        elif normalized_periodic_role == 'batch':
            normalized_periodic_justification = 'batched_signal_aggregation'
        elif normalized_periodic_role == 'maintenance':
            normalized_periodic_justification = 'state_retention_maintenance'
        elif normalized_periodic_role == 'polling':
            normalized_periodic_justification = 'external_source_polling'
        else:
            normalized_periodic_justification = 'manual_only'
    return {
        'primary_trigger': normalized_primary_trigger,
        'periodic_role': normalized_periodic_role,
        'supports_periodic_schedule': resolved_supports_periodic_schedule,
        'periodic_justification': normalized_periodic_justification,
    }


def resolve_job_trigger_policy(
    *,
    job_name: str,
    default_policies: Optional[Mapping[str, Mapping[str, Any]]] = None,
) -> Dict[str, object]:
    """Resolve canonical trigger semantics for one managed Temporal job."""
    policy_map = default_policies if default_policies is not None else JOB_TRIGGER_POLICIES
    normalized_job = normalize_job_name(job_name)
    base = dict(policy_map.get(normalized_job) or {})
    return build_trigger_policy(
        primary_trigger=base.get(
            'primary_trigger',
            'periodic' if normalized_job in DEFAULT_PERIODIC_JOB_NAMES else 'manual',
        ),
        periodic_role=base.get('periodic_role', 'none'),
        supports_periodic_schedule=base.get('supports_periodic_schedule'),
        periodic_justification=base.get('periodic_justification', ''),
    )

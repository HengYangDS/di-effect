"""Managed Temporal workflow visibility contract helpers.

Responsibility: define durable visibility projections and search-attribute contracts for managed Temporal workflows.
Usage: import from Temporal workers, managed-workflow control surfaces, and runtime lifecycle convergence flows.
Boundary: visibility payload shaping only; no Temporal SDK bindings, CLI behavior, or workflow execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import Sequence

# ============================================================================
# Types and Constants
# ============================================================================

MANAGED_CONTROL_STATE_MEMO_KEY = 'managed_control_state'
_VISIBILITY_PENDING_LANE_LIMIT = 5
_MANAGED_CONTROL_SEARCH_ATTRIBUTE_SPECS = (
    {'name': 'DiEffectManagedJobName', 'type': 'Keyword'},
    {'name': 'DiEffectManagedScheduleId', 'type': 'Keyword'},
    {'name': 'DiEffectManagedControlModel', 'type': 'Keyword'},
    {'name': 'DiEffectManagedWorkflowStatus', 'type': 'Keyword'},
    {'name': 'DiEffectManagedCurrentLane', 'type': 'Keyword'},
    {'name': 'DiEffectManagedLastLane', 'type': 'Keyword'},
    {'name': 'DiEffectManagedLastLaneStatus', 'type': 'Keyword'},
    {'name': 'DiEffectManagedLastLaneExitCode', 'type': 'Int'},
    {'name': 'DiEffectManagedAvailableControls', 'type': 'KeywordList'},
    {'name': 'DiEffectManagedPendingLaneCount', 'type': 'Int'},
    {'name': 'DiEffectManagedProcessedLanesTotal', 'type': 'Int'},
    {'name': 'DiEffectManagedCancelRequested', 'type': 'Bool'},
    {'name': 'DiEffectManagedRetryRequested', 'type': 'Bool'},
)

# ============================================================================
# Public API
# ============================================================================


def managed_control_search_attribute_specs() -> List[Dict[str, str]]:
    """Return the canonical managed-control search-attribute contract."""
    return [dict(spec) for spec in _MANAGED_CONTROL_SEARCH_ATTRIBUTE_SPECS]


def build_managed_control_visibility_projection(
    snapshot: Mapping[str, object],
) -> Dict[str, object]:
    """Build the compact managed-control visibility projection."""
    pending_rows = [
        _compact_visibility_lane_request(_mapping_payload(item))
        for item in _object_list(snapshot.get('pending_lanes'))[:_VISIBILITY_PENDING_LANE_LIMIT]
        if isinstance(item, Mapping)
    ]
    pending_lane_count = _coerce_int(snapshot.get('pending_lane_count'))
    return {
        'job_name': str(snapshot.get('job_name') or '').strip(),
        'schedule_id': str(snapshot.get('schedule_id') or '').strip(),
        'workflow_control_model': str(snapshot.get('workflow_control_model') or '').strip(),
        'status': str(snapshot.get('status') or '').strip(),
        'current_lane': str(snapshot.get('current_lane') or '').strip(),
        'pending_lane_count': pending_lane_count,
        'pending_lanes': pending_rows,
        'pending_lanes_truncated': pending_lane_count > len(pending_rows),
        'processed_lanes_total': _coerce_int(snapshot.get('processed_lanes_total')),
        'available_controls': _normalized_string_list(snapshot.get('available_controls')),
        'cancel_requested': bool(snapshot.get('cancel_requested')),
        'cancel_reason': str(snapshot.get('cancel_reason') or '').strip(),
        'retry_requested': bool(snapshot.get('retry_requested')),
        'retry_reason': str(snapshot.get('retry_reason') or '').strip(),
        'last_lane_result': _compact_visibility_lane_result(snapshot.get('last_lane_result')),
    }


def build_managed_control_search_attribute_values(
    projection: Mapping[str, object],
) -> Dict[str, object]:
    """Project compact managed-control state into search-attribute values."""
    available_controls = _normalized_string_list(projection.get('available_controls'))
    current_lane = str(projection.get('current_lane') or '').strip()
    last_lane_result = _compact_visibility_lane_result(projection.get('last_lane_result'))
    last_lane_visible = _has_visible_lane_result(last_lane_result)
    return {
        'DiEffectManagedJobName': str(projection.get('job_name') or '').strip() or None,
        'DiEffectManagedScheduleId': str(projection.get('schedule_id') or '').strip() or None,
        'DiEffectManagedControlModel': str(projection.get('workflow_control_model') or '').strip()
        or None,
        'DiEffectManagedWorkflowStatus': str(projection.get('status') or '').strip() or None,
        'DiEffectManagedCurrentLane': current_lane or None,
        'DiEffectManagedLastLane': (
            str(last_lane_result.get('lane') or '').strip() or None if last_lane_visible else None
        ),
        'DiEffectManagedLastLaneStatus': (
            str(last_lane_result.get('status') or '').strip() or None if last_lane_visible else None
        ),
        'DiEffectManagedLastLaneExitCode': (
            _coerce_int(last_lane_result.get('exit_code')) if last_lane_visible else None
        ),
        'DiEffectManagedAvailableControls': available_controls or None,
        'DiEffectManagedPendingLaneCount': _coerce_int(projection.get('pending_lane_count')),
        'DiEffectManagedProcessedLanesTotal': _coerce_int(projection.get('processed_lanes_total')),
        'DiEffectManagedCancelRequested': bool(projection.get('cancel_requested')),
        'DiEffectManagedRetryRequested': bool(projection.get('retry_requested')),
    }


def build_managed_control_visibility_from_search_attribute_values(
    values: Mapping[str, object],
) -> Dict[str, object]:
    """Hydrate one compact managed-control projection from search-attribute values."""
    names = tuple(spec['name'] for spec in _MANAGED_CONTROL_SEARCH_ATTRIBUTE_SPECS)
    if not any(name in values for name in names):
        return {}
    last_lane_result = _lane_result_from_search_attribute_values(values)
    return {
        'job_name': str(values.get('DiEffectManagedJobName') or '').strip(),
        'schedule_id': str(values.get('DiEffectManagedScheduleId') or '').strip(),
        'workflow_control_model': str(values.get('DiEffectManagedControlModel') or '').strip(),
        'status': str(values.get('DiEffectManagedWorkflowStatus') or '').strip(),
        'current_lane': str(values.get('DiEffectManagedCurrentLane') or '').strip(),
        'pending_lane_count': _coerce_int(values.get('DiEffectManagedPendingLaneCount')),
        'pending_lanes': [],
        'processed_lanes_total': _coerce_int(values.get('DiEffectManagedProcessedLanesTotal')),
        'available_controls': _normalized_string_list(
            values.get('DiEffectManagedAvailableControls')
        ),
        'cancel_requested': bool(values.get('DiEffectManagedCancelRequested')),
        'cancel_reason': '',
        'retry_requested': bool(values.get('DiEffectManagedRetryRequested')),
        'retry_reason': '',
        'last_lane_result': last_lane_result,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _compact_visibility_lane_request(request: Mapping[str, object]) -> Dict[str, object]:
    """Build one compact lane-request projection for managed-control visibility."""
    return {
        'lane': str(request.get('lane') or '').strip(),
        'job_name': str(request.get('job_name') or '').strip(),
        'invocation_trigger': str(request.get('invocation_trigger') or '').strip(),
        'invocation_reason': str(request.get('invocation_reason') or '').strip(),
        'source_status': str(request.get('source_status') or '').strip(),
    }


def _compact_visibility_lane_result(raw: object) -> Dict[str, object]:
    """Build one compact lane-result projection for managed-control visibility."""
    result = _mapping_payload(raw)
    return {
        'lane': str(result.get('lane') or '').strip(),
        'job_name': str(result.get('job_name') or '').strip(),
        'status': str(result.get('status') or '').strip(),
        'reason': str(result.get('reason') or '').strip(),
        'workflow_status': str(result.get('workflow_status') or '').strip(),
        'workflow_id': str(result.get('workflow_id') or '').strip(),
        'run_id': str(result.get('run_id') or '').strip(),
        'exit_code': _coerce_int(result.get('exit_code')),
        'elapsed_seconds': _coerce_float(result.get('elapsed_seconds')),
    }


def _has_visible_lane_result(result: Mapping[str, object]) -> bool:
    """Return whether one lane result has enough identity to publish as visibility."""
    for key in ('lane', 'job_name', 'status', 'reason', 'workflow_status', 'workflow_id', 'run_id'):
        if str(result.get(key) or '').strip():
            return True
    return False


def _lane_result_from_search_attribute_values(values: Mapping[str, object]) -> Dict[str, object]:
    """Build one last-lane result from queryable search-attribute facets."""
    lane = str(values.get('DiEffectManagedLastLane') or '').strip()
    status = str(values.get('DiEffectManagedLastLaneStatus') or '').strip()
    exit_code = _coerce_int(values.get('DiEffectManagedLastLaneExitCode'))
    if not lane and not status and exit_code == 0:
        return {}
    return {'lane': lane, 'status': status, 'exit_code': exit_code}


def _normalized_string_list(raw: object) -> List[str]:
    """Normalize one list-like payload into stable string tokens."""
    if isinstance(raw, str):
        values: Sequence[object] = [raw]
    elif isinstance(raw, (list, tuple, set)):
        values = list(raw)
    else:
        values = []
    normalized: List[str] = []
    for item in values:
        token = str(item or '').strip()
        if token:
            normalized.append(token)
    return normalized


def _mapping_payload(raw: object) -> Dict[str, object]:
    if not isinstance(raw, Mapping):
        return {}
    return {str(key): value for key, value in raw.items()}


def _object_list(raw: object) -> List[object]:
    return list(raw) if isinstance(raw, list) else []


def _coerce_int(value: object) -> int:
    """Coerce one possibly-empty value to int."""
    if value is None:
        return 0
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    token = str(value).strip()
    if not token:
        return 0
    try:
        return int(token)
    except (TypeError, ValueError):
        return 0


def _coerce_float(value: object) -> float:
    """Coerce one possibly-empty value to float."""
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    token = str(value).strip()
    if not token:
        return 0.0
    try:
        return float(token)
    except (TypeError, ValueError):
        return 0.0

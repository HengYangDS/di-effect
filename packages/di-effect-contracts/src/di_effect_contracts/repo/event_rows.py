"""Event row normalization helpers.

Responsibility: Normalize cross-schema event rows so telemetry, dashboards, and
learning loops share one contract.
Usage: Import from repo tooling that reads control-plane, chronicle, or
transitional runtime events.
Boundary: Pure field normalization only; no IO, scoring, or reporting side
effects.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Dict
from typing import Iterable
from typing import Optional

from di_effect_compat.datetime import datetime_fromisoformat
from di_effect_contracts.repo.chronicle_rows import chronicle_is_event
from di_effect_contracts.repo.chronicle_rows import chronicle_row_timestamp

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'event_has',
    'event_payload',
    'event_status',
    'event_task_id',
    'event_text',
    'event_timestamp',
    'event_timestamp_token',
    'event_type',
    'event_value',
]

# ============================================================================
# Constants
# ============================================================================

_EVENT_TIMESTAMP_FIELDS = (
    'ts',
    'recorded_at_utc',
    'generated_at_utc',
    'timestamp',
    'finished_at',
    'started_at',
    'generated_at',
    'created_at',
    'updated_at',
)
_EVENT_STATUS_FIELDS = ('status', 'task_status', 'state')
_EVENT_TASK_ID_FIELDS = ('task_id',)

# ============================================================================
# Public API
# ============================================================================


def event_payload(row: Dict[str, object]) -> Dict[str, object]:
    """Return a normalized payload mapping for one event row."""
    payload = row.get('payload')
    return dict(payload) if isinstance(payload, dict) else {}


def event_has(row: Dict[str, object], key: str) -> bool:
    """Return whether one field exists on the event envelope or payload."""
    payload = event_payload(row)
    return key in row or key in payload


def event_type(row: Dict[str, object]) -> str:
    """Resolve the business event type across direct and chronicle envelopes."""
    payload = event_payload(row)
    row_type = _mapping_text(row, ('type',))
    if chronicle_is_event(row):
        chronicle_type = _mapping_text(row, ('event_type',))
        if chronicle_type:
            return chronicle_type
        return _mapping_text(payload, ('type', 'event_type'))
    if row_type:
        return row_type
    direct = _mapping_text(row, ('event_type',))
    if direct:
        return direct
    return _mapping_text(payload, ('type', 'event_type'))


def event_task_id(row: Dict[str, object]) -> str:
    """Resolve one task id from top-level or payload fields."""
    direct = _mapping_text(row, _EVENT_TASK_ID_FIELDS)
    if direct:
        return direct
    return _mapping_text(event_payload(row), _EVENT_TASK_ID_FIELDS)


def event_status(row: Dict[str, object]) -> str:
    """Resolve one normalized status token from event or payload fields."""
    if event_type(row) == 'claim':
        return 'now'
    direct = _mapping_text(row, _EVENT_STATUS_FIELDS)
    if direct:
        return direct
    return _mapping_text(event_payload(row), _EVENT_STATUS_FIELDS)


def event_timestamp(row: Dict[str, object]) -> Optional[datetime]:
    """Resolve one normalized timestamp from common event schemas."""
    if chronicle_is_event(row):
        chronicle_timestamp = chronicle_row_timestamp(row)
        if chronicle_timestamp:
            parsed = _parse_utc_timestamp(chronicle_timestamp)
            if parsed is not None:
                return parsed
    parsed = _mapping_timestamp(row, _EVENT_TIMESTAMP_FIELDS)
    if parsed is not None:
        return parsed
    return _mapping_timestamp(event_payload(row), _EVENT_TIMESTAMP_FIELDS)


def event_timestamp_token(row: Dict[str, object]) -> str:
    """Resolve the first populated timestamp token without parsing side effects."""
    if chronicle_is_event(row):
        chronicle_timestamp = chronicle_row_timestamp(row)
        if chronicle_timestamp:
            return chronicle_timestamp
    token = _mapping_token(row, _EVENT_TIMESTAMP_FIELDS)
    if token:
        return token
    return _mapping_token(event_payload(row), _EVENT_TIMESTAMP_FIELDS)


def event_value(row: Dict[str, object], key: str) -> object:
    """Resolve one field value across direct and payload-backed event rows."""
    if key == 'type':
        return event_type(row)
    if key == 'task_id':
        return event_task_id(row)
    if key == 'status':
        return event_status(row)
    if key == 'ts':
        return event_timestamp_token(row)
    if key in row:
        return row.get(key)
    payload = event_payload(row)
    if key in payload:
        return payload.get(key)
    return None


def event_text(row: Dict[str, object], key: str, default: str = '') -> str:
    """Resolve one string field across direct and payload-backed event rows."""
    value = event_value(row, key)
    if value in (None, '', [], {}):
        return default
    return str(value)


# ============================================================================
# Private Helpers
# ============================================================================


def _mapping_value(mapping: object, keys: Iterable[str]) -> object:
    """Return the first populated field from one mapping."""
    if not isinstance(mapping, dict):
        return None
    for key in keys:
        value = mapping.get(key)
        if value not in (None, '', [], {}):
            return value
    return None


def _mapping_text(mapping: object, keys: Iterable[str]) -> str:
    """Return the first non-empty string field from one mapping."""
    value = _mapping_value(mapping, keys)
    return str(value or '').strip()


def _mapping_token(mapping: object, keys: Iterable[str]) -> str:
    """Return the first non-empty token from one mapping without type coercion."""
    if not isinstance(mapping, dict):
        return ''
    for key in keys:
        token = str(mapping.get(key) or '').strip()
        if token:
            return token
    return ''


def _mapping_timestamp(mapping: object, keys: Iterable[str]) -> Optional[datetime]:
    """Return the first parseable timestamp field from one mapping."""
    if not isinstance(mapping, dict):
        return None
    for key in keys:
        parsed = _coerce_timestamp(mapping.get(key))
        if parsed is not None:
            return parsed
    return None


def _coerce_timestamp(raw: object) -> Optional[datetime]:
    """Coerce one timestamp-like value into aware UTC datetime."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        try:
            return datetime.fromtimestamp(float(raw), tz=timezone.utc)
        except (OSError, OverflowError, ValueError):
            return None
    return _parse_utc_timestamp(str(raw))


def _parse_utc_timestamp(raw: str) -> Optional[datetime]:
    """Parse an ISO8601 timestamp and normalize it to aware UTC."""
    value = raw.strip()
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

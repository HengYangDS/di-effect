"""CDC event normalization and ordering.

Responsibility: Normalize CDC events and derive ordering keys.
Usage: Use when ingesting or validating CDC payloads.
Boundary: Does not merge events or manage checkpoints.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
from datetime import datetime
from datetime import timezone
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_data.cdc._shared import _coerce_int
from di_effect_data.cdc._shared import _resolve_op_ts

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Event',
    'Row',
    'checkpoint_sort_key',
    'event_sort_key',
    'normalize_cdc_event',
    'normalize_cdc_events',
    'parse_ts',
    'payload_hash',
    'payload_text',
]

# ============================================================================
# Types and Constants
# ============================================================================

Event = Dict[str, object]
Row = Dict[str, object]

_ALLOWED_OPS = {
    'c': 'c',
    'u': 'u',
    'd': 'd',
    'create': 'c',
    'insert': 'c',
    'update': 'u',
    'delete': 'd',
}

# ============================================================================
# Public API
# ============================================================================


def parse_ts(value: str) -> datetime:
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%S').replace(tzinfo=timezone.utc)


def payload_text(payload: object) -> str:
    if payload is None:
        return ''
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, sort_keys=True)


def payload_hash(payload: object) -> str:
    payload_str = payload_text(payload)
    digest = hashlib.sha256(payload_str.encode('utf-8')).hexdigest()
    return f'sha256:{digest}'


def normalize_cdc_event(event: Mapping[str, object]) -> Event:
    pk = event.get('pk')
    if pk is None:
        raise ValueError('cdc event missing pk')
    op_type = _normalize_op(event.get('op_type', event.get('op')))
    op_ts = _resolve_op_ts(event)
    source_seq = _coerce_int(event.get('source_seq', event.get('seq', 0)))
    ingest_ts = str(event.get('ingest_ts') or op_ts)
    payload = event.get('payload')
    if payload is None and 'after' in event:
        payload = event.get('after')
    if payload is None and 'data' in event:
        payload = event.get('data')
    digest = event.get('hash') or event.get('payload_hash') or payload_hash(payload)

    normalized = dict(event)
    normalized.update(
        {
            'pk': str(pk),
            'op_type': op_type,
            'op_ts': op_ts,
            'source_seq': source_seq,
            'ingest_ts': ingest_ts,
            'payload': payload,
            'hash': str(digest),
        }
    )
    normalized.setdefault('op', op_type)
    normalized.setdefault('source_ts', op_ts)
    normalized.setdefault('after', payload)
    return normalized


def normalize_cdc_events(events: Iterable[Mapping[str, object]]) -> List[Event]:
    return [normalize_cdc_event(event) for event in events]


def event_sort_key(event: Mapping[str, object]) -> Tuple[str, datetime, int]:
    op_ts = _resolve_op_ts(event)
    return (
        str(event['pk']),
        parse_ts(op_ts),
        _coerce_int(event.get('source_seq', 0)),
    )


def checkpoint_sort_key(event: Mapping[str, object]) -> Tuple[datetime, int]:
    op_ts = _resolve_op_ts(event)
    return (
        parse_ts(op_ts),
        _coerce_int(event.get('source_seq', 0)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_op(value: object) -> str:
    """Normalize op."""
    if value is None:
        raise ValueError('cdc op is required')
    op_raw = str(value).strip().lower()
    op = _ALLOWED_OPS.get(op_raw)
    if op is None:
        raise ValueError(f'unsupported cdc op: {value!r}')
    return op

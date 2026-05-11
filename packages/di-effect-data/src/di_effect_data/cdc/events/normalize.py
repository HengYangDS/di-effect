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

from di_effect_core.normalize.numbers import normalize_int
from di_effect_data.cdc.events.timestamps import require_source_ts

# ============================================================================
# Types and Constants
# ============================================================================

Event = Dict[str, object]
Row = Dict[str, object]
_ALLOWED_OPS = {
    'c': 'c',
    'u': 'u',
    'd': 'd',
    'r': 'c',
}
_DEPRECATED_FIELDS = (
    'after',
    'before',
    'data',
    'op_ts',
    'op_type',
    'payload_hash',
    'ts',
)

# ============================================================================
# Public API
# ============================================================================


def parse_ts(value: str) -> datetime:
    """Parse an ISO-like timestamp into UTC datetime."""
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%S').replace(tzinfo=timezone.utc)


def payload_text(payload: object) -> str:
    """Return a deterministic text representation for payload hashing."""
    if payload is None:
        return ''
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, sort_keys=True)


def payload_hash(payload: object) -> str:
    """Compute a sha256 hash for a payload."""
    payload_str = payload_text(payload)
    digest = hashlib.sha256(payload_str.encode('utf-8')).hexdigest()
    return f'sha256:{digest}'


def normalize_cdc_event(event: Mapping[str, object]) -> Event:
    """Normalize a CDC event payload."""
    pk = event.get('pk')
    if pk is None:
        raise ValueError('cdc event missing pk')
    _reject_deprecated_fields(event)
    op = _normalize_op(event.get('op'))
    source_ts = require_source_ts(event)
    source_seq = normalize_int(event.get('source_seq', 0))
    ingest_ts = str(event.get('ingest_ts') or source_ts)
    payload = event.get('payload')
    if payload is None and op != 'd':
        raise ValueError('cdc event missing payload')
    digest = _normalize_hash(event.get('hash'), payload)

    normalized = dict(event)
    normalized.update(
        {
            'pk': str(pk),
            'op': op,
            'source_ts': source_ts,
            'source_seq': source_seq,
            'ingest_ts': ingest_ts,
            'payload': payload,
            'hash': digest,
        }
    )
    return normalized


def normalize_cdc_events(events: Iterable[Mapping[str, object]]) -> List[Event]:
    """Normalize a sequence of CDC events."""
    return [normalize_cdc_event(event) for event in events]


def event_sort_key(event: Mapping[str, object]) -> Tuple[str, datetime, int]:
    """Build a sort key for CDC event ordering."""
    source_ts = require_source_ts(event)
    return (
        str(event['pk']),
        parse_ts(source_ts),
        normalize_int(event.get('source_seq', 0)),
    )


def checkpoint_sort_key(event: Mapping[str, object]) -> Tuple[datetime, int]:
    """Build a checkpoint ordering key for CDC events."""
    source_ts = require_source_ts(event)
    return (
        parse_ts(source_ts),
        normalize_int(event.get('source_seq', 0)),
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


def _reject_deprecated_fields(event: Mapping[str, object]) -> None:
    """Reject deprecated CDC field aliases."""
    deprecated = [key for key in _DEPRECATED_FIELDS if key in event]
    if deprecated:
        names = ', '.join(sorted(deprecated))
        raise ValueError(f'cdc event contains deprecated fields: {names}')


def _normalize_hash(value: object, payload: object) -> str:
    """Normalize payload hash to sha256 format."""
    if value is None:
        return payload_hash(payload)
    digest = str(value)
    if not digest.startswith('sha256:') or len(digest) <= len('sha256:'):
        raise ValueError('hash must be a sha256:<digest> string')
    return digest

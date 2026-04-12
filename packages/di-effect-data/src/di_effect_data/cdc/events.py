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
from di_effect_data.cdc._shared import _require_source_ts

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
    """Parse an ISO-like timestamp into UTC datetime.

    Args:
        value (str): Timestamp string in ``%Y-%m-%dT%H:%M:%S`` format.

    Returns:
        datetime: Parsed UTC datetime.
    """
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%S').replace(tzinfo=timezone.utc)


def payload_text(payload: object) -> str:
    """Return a deterministic text representation for payload hashing.

    Args:
        payload (object): Payload value to normalize.

    Returns:
        str: Normalized payload string.
    """
    if payload is None:
        return ''
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, sort_keys=True)


def payload_hash(payload: object) -> str:
    """Compute a sha256 hash for a payload.

    Args:
        payload (object): Payload value to hash.

    Returns:
        str: ``.
    """
    payload_str = payload_text(payload)
    digest = hashlib.sha256(payload_str.encode('utf-8')).hexdigest()
    return f'sha256:{digest}'


def normalize_cdc_event(event: Mapping[str, object]) -> Event:
    """Normalize a CDC event payload.

    Args:
        event (Mapping[str, object]): Raw CDC event mapping.

    Returns:
        Event: Normalized CDC event mapping.

    Raises:
        ValueError: When required fields are missing.
    """
    pk = event.get('pk')
    if pk is None:
        raise ValueError('cdc event missing pk')
    _reject_deprecated_fields(event)
    op = _normalize_op(event.get('op'))
    source_ts = _require_source_ts(event)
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
    """Normalize a sequence of CDC events.

    Args:
        events (Iterable[Mapping[str, object]]): Iterable of raw CDC events.

    Returns:
        List[Event]: List of normalized events.
    """
    return [normalize_cdc_event(event) for event in events]


def event_sort_key(event: Mapping[str, object]) -> Tuple[str, datetime, int]:
    """Build a sort key for CDC event ordering.

    Args:
        event (Mapping[str, object]): CDC event mapping.

    Returns:
        Tuple[str, datetime, int]: Tuple of (pk, source_ts, source_seq) values.
    """
    source_ts = _require_source_ts(event)
    return (
        str(event['pk']),
        parse_ts(source_ts),
        normalize_int(event.get('source_seq', 0)),
    )


def checkpoint_sort_key(event: Mapping[str, object]) -> Tuple[datetime, int]:
    """Build a checkpoint ordering key for CDC events.

    Args:
        event (Mapping[str, object]): CDC event mapping.

    Returns:
        Tuple[datetime, int]: Tuple of (source_ts, source_seq) values.
    """
    source_ts = _require_source_ts(event)
    return (
        parse_ts(source_ts),
        normalize_int(event.get('source_seq', 0)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_op(value: object) -> str:
    """Normalize op.

    Args:
        value (object): Input value.

    Returns:
        str: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if value is None:
        raise ValueError('cdc op is required')
    op_raw = str(value).strip().lower()
    op = _ALLOWED_OPS.get(op_raw)
    if op is None:
        raise ValueError(f'unsupported cdc op: {value!r}')
    return op


def _reject_deprecated_fields(event: Mapping[str, object]) -> None:
    """Reject deprecated CDC field aliases.

    Args:
        event (Mapping[str, object]): CDC event mapping to validate.

    Raises:
        ValueError: When obsolete aliases are present.
    """
    deprecated = [key for key in _DEPRECATED_FIELDS if key in event]
    if deprecated:
        names = ', '.join(sorted(deprecated))
        raise ValueError(f'cdc event contains deprecated fields: {names}')


def _normalize_hash(value: object, payload: object) -> str:
    """Normalize payload hash to sha256 format.

    Args:
        value (object): Explicit hash value or None to compute.
        payload (object): Payload used to compute the hash when missing.

    Returns:
        str: Normalized sha256 hash string.

    Raises:
        ValueError: When the supplied hash is not a sha256 string.
    """
    if value is None:
        return payload_hash(payload)
    digest = str(value)
    if not digest.startswith('sha256:') or len(digest) <= len('sha256:'):
        raise ValueError('hash must be a sha256:<digest> string')
    return digest

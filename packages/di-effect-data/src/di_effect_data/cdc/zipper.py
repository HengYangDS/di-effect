"""CDC zipper table operations.

Responsibility: Build zipper rows and apply CDC event streams.
Usage: Use to generate or update PIT zipper tables.
Boundary: Does not validate sources beyond normalization.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.numbers import normalize_int
from di_effect_data.cdc._shared import _require_source_ts
from di_effect_data.cdc.events import Row
from di_effect_data.cdc.events import event_sort_key
from di_effect_data.cdc.events import normalize_cdc_events
from di_effect_data.cdc.events import payload_hash
from di_effect_data.cdc.events import payload_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'FAR_FUTURE_TS',
    'apply_cdc_events',
    'build_zipper_row',
    'merge_cdc_events',
]

# ============================================================================
# Types and Constants
# ============================================================================

FAR_FUTURE_TS = '2099-12-31T23:59:59'

# ============================================================================
# Public API
# ============================================================================


def build_zipper_row(
    pk: str,
    payload: str,
    *,
    source_ts: str,
    source_seq: int,
    ingest_ts: str,
    op: str,
    version: int,
    valid_to_ts: str,
    is_current: bool,
    payload_hash_value: Optional[str] = None,
) -> Row:
    """Build a zipper table row.

    Args:
        pk (str): Primary key value.
        payload (str): Serialized payload.
        source_ts (str): Source timestamp.
        source_seq (int): Source sequence number.
        ingest_ts (str): Ingest timestamp.
        op (str): Operation type.
        version (int): Version number.
        valid_to_ts (str): Valid-to timestamp.
        is_current (bool): Whether the row is current.
        payload_hash_value (Optional[str]): Optional payload hash.

    Returns:
        Row: Zipper row mapping.
    """
    row: Row = {
        'pk': pk,
        'payload': payload,
        'valid_from_ts': source_ts,
        'valid_to_ts': valid_to_ts,
        'is_current': is_current,
        'version': version,
        'op': op,
        'source_ts': source_ts,
        'source_seq': source_seq,
        'ingest_ts': ingest_ts,
    }
    if payload_hash_value is not None:
        row['hash'] = payload_hash_value
    return row


def merge_cdc_events(events: Iterable[Mapping[str, object]]) -> List[Row]:
    """Merge CDC events into zipper rows.

    Args:
        events (Iterable[Mapping[str, object]]): Iterable of CDC event mappings.

    Returns:
        List[Row]: Zipper rows generated from the events.
    """
    ordered = sorted(normalize_cdc_events(events), key=event_sort_key)
    rows: List[Row] = []
    current_index: Dict[str, int] = {}
    current_hash: Dict[str, str] = {}
    current_version: Dict[str, int] = {}
    for event in ordered:
        pk = str(event['pk'])
        op = str(event.get('op'))
        payload = event.get('payload')
        payload_value = '' if op == 'd' else payload_text(payload)
        digest = str(event.get('hash') or payload_hash(payload))
        source_ts = _require_source_ts(event)
        source_seq = normalize_int(event.get('source_seq', 0))
        ingest_ts = str(event.get('ingest_ts') or source_ts)

        if pk not in current_index:
            version = 1
            rows.append(
                build_zipper_row(
                    pk,
                    payload_value,
                    source_ts=source_ts,
                    source_seq=source_seq,
                    ingest_ts=ingest_ts,
                    op=op,
                    version=version,
                    valid_to_ts=FAR_FUTURE_TS,
                    is_current=True,
                    payload_hash_value=digest,
                )
            )
            current_index[pk] = len(rows) - 1
            current_hash[pk] = digest
            current_version[pk] = version
            continue

        if op != 'd' and digest == current_hash.get(pk):
            continue

        idx = current_index[pk]
        rows[idx]['valid_to_ts'] = source_ts
        rows[idx]['is_current'] = False
        version = current_version[pk] + 1
        rows.append(
            build_zipper_row(
                pk,
                payload_value,
                source_ts=source_ts,
                source_seq=source_seq,
                ingest_ts=ingest_ts,
                op=op,
                version=version,
                valid_to_ts=FAR_FUTURE_TS,
                is_current=True,
                payload_hash_value=digest,
            )
        )
        current_index[pk] = len(rows) - 1
        current_hash[pk] = digest
        current_version[pk] = version
    return rows


def apply_cdc_events(
    existing_rows: Iterable[Mapping[str, object]],
    events: Iterable[Mapping[str, object]],
) -> List[Row]:
    """Apply CDC events to an existing zipper table.

    Args:
        existing_rows (Iterable[Mapping[str, object]]): Existing zipper rows.
        events (Iterable[Mapping[str, object]]): CDC events to apply.

    Returns:
        List[Row]: Updated zipper rows after applying the events.
    """
    rows: List[Row] = [dict(row) for row in existing_rows]
    ordered = sorted(normalize_cdc_events(events), key=event_sort_key)
    if not ordered:
        return rows

    current_index: Dict[str, int] = {}
    current_hash: Dict[str, str] = {}
    current_version: Dict[str, int] = {}
    for idx, row in enumerate(rows):
        if not row.get('is_current'):
            continue
        pk_raw = row.get('pk')
        if pk_raw is None:
            continue
        pk = str(pk_raw)
        current_index[pk] = idx
        current_hash[pk] = str(row.get('hash') or payload_hash(row.get('payload')))
        version_raw = row.get('version')
        current_version[pk] = normalize_int(version_raw, default=1)

    for event in ordered:
        pk = str(event['pk'])
        op = str(event.get('op'))
        payload = event.get('payload')
        payload_value = '' if op == 'd' else payload_text(payload)
        digest = str(event.get('hash') or payload_hash(payload))
        source_ts = _require_source_ts(event)
        source_seq = normalize_int(event.get('source_seq', 0))
        ingest_ts = str(event.get('ingest_ts') or source_ts)

        if pk not in current_index:
            version = 1
            rows.append(
                build_zipper_row(
                    pk,
                    payload_value,
                    source_ts=source_ts,
                    source_seq=source_seq,
                    ingest_ts=ingest_ts,
                    op=op,
                    version=version,
                    valid_to_ts=FAR_FUTURE_TS,
                    is_current=True,
                    payload_hash_value=digest,
                )
            )
            current_index[pk] = len(rows) - 1
            current_hash[pk] = digest
            current_version[pk] = version
            continue

        if op != 'd' and digest == current_hash.get(pk):
            continue

        idx = current_index[pk]
        rows[idx]['valid_to_ts'] = source_ts
        rows[idx]['is_current'] = False
        version = current_version[pk] + 1
        rows.append(
            build_zipper_row(
                pk,
                payload_value,
                source_ts=source_ts,
                source_seq=source_seq,
                ingest_ts=ingest_ts,
                op=op,
                version=version,
                valid_to_ts=FAR_FUTURE_TS,
                is_current=True,
                payload_hash_value=digest,
            )
        )
        current_index[pk] = len(rows) - 1
        current_hash[pk] = digest
        current_version[pk] = version

    return rows

"""CDC and PIT helpers for the data platform DSL."""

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
from typing import Optional
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Event',
    'Row',
    'FAR_FUTURE_TS',
    'apply_cdc_events',
    'build_checkpoint',
    'build_watermark',
    'build_zipper_row',
    'checkpoint_sort_key',
    'compute_cdc_metrics',
    'event_sort_key',
    'merge_cdc_events',
    'normalize_cdc_event',
    'normalize_cdc_events',
    'parse_ts',
    'payload_hash',
    'payload_text',
]

# ============================================================================
# Types and Constants
# ============================================================================

FAR_FUTURE_TS = '2099-12-31T23:59:59'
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

Event = Dict[str, object]
Row = Dict[str, object]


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


def build_zipper_row(  # noqa: PLR0913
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
    row = {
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
    ordered = sorted(normalize_cdc_events(events), key=event_sort_key)
    rows: List[Row] = []
    current_index: Dict[str, int] = {}
    current_hash: Dict[str, str] = {}
    current_version: Dict[str, int] = {}
    for event in ordered:
        pk = str(event['pk'])
        op = str(event.get('op_type') or event.get('op'))
        payload = '' if op == 'd' else payload_text(event.get('payload'))
        digest = str(event.get('hash') or payload_hash(event.get('payload')))
        source_ts = _resolve_op_ts(event)
        source_seq = _coerce_int(event.get('source_seq', 0))
        ingest_ts = str(event.get('ingest_ts') or source_ts)

        if pk not in current_index:
            version = 1
            rows.append(
                build_zipper_row(
                    pk,
                    payload,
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
                payload,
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
    """Apply CDC events to an existing zipper table."""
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
        current_version[pk] = _coerce_int(version_raw, default=1)

    for event in ordered:
        pk = str(event['pk'])
        op = str(event.get('op_type') or event.get('op'))
        payload = event.get('payload')
        if payload is None and 'after' in event:
            payload = event.get('after')
        if payload is None and 'data' in event:
            payload = event.get('data')
        payload_value = '' if op == 'd' else payload_text(payload)
        digest = str(event.get('hash') or payload_hash(payload))
        source_ts = _resolve_op_ts(event)
        source_seq = _coerce_int(event.get('source_seq', 0))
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


def build_checkpoint(
    events: Iterable[Mapping[str, object]],
    *,
    table: str = 'orders',
) -> Dict[str, object]:
    ordered = sorted(normalize_cdc_events(events), key=checkpoint_sort_key)
    if not ordered:
        return {}
    last = ordered[-1]
    checkpoint = {
        'table': table,
        'last_ingest_ts': last.get('ingest_ts'),
        'last_source_ts': _resolve_op_ts(last),
        'last_source_seq': last.get('source_seq'),
    }
    extra_fields = {
        'binlog_file': 'last_binlog_file',
        'gtid': 'last_gtid',
        'log_pos': 'last_log_pos',
        'server_id': 'last_server_id',
    }
    for src_key, dst_key in extra_fields.items():
        if src_key in last:
            checkpoint[dst_key] = last.get(src_key)
    checkpoint['last_hash'] = last.get('hash')
    return checkpoint


def build_watermark(
    events: Iterable[Mapping[str, object]],
    *,
    job: str = 'cdc',
    table_name: str = 'orders',
    updated_at: Optional[str] = None,
) -> Dict[str, object]:
    ordered = sorted(normalize_cdc_events(events), key=checkpoint_sort_key)
    if not ordered:
        return {}
    last = ordered[-1]
    event_time = _resolve_op_ts(last)
    if updated_at is None:
        updated_at = str(last.get('ingest_ts') or event_time)
    return {
        'job': str(job),
        'table_name': str(table_name),
        'event_time': event_time,
        'updated_at': updated_at,
    }


def compute_cdc_metrics(events: Iterable[Mapping[str, object]]) -> Dict[str, object]:
    normalized = normalize_cdc_events(events)
    if not normalized:
        return {}
    op_counts: Dict[str, int] = {'c': 0, 'u': 0, 'd': 0}
    binlog_counts: Dict[str, int] = {}
    table_counts: Dict[str, int] = {}
    lags: List[int] = []
    seq_values: List[int] = []
    log_positions: List[int] = []
    for event in normalized:
        op = str(event.get('op_type') or event.get('op'))
        op_counts[op] = op_counts.get(op, 0) + 1
        table = event.get('table')
        if table:
            key = str(table)
            table_counts[key] = table_counts.get(key, 0) + 1
        binlog_file = event.get('binlog_file')
        if binlog_file:
            key = str(binlog_file)
            binlog_counts[key] = binlog_counts.get(key, 0) + 1
        source_ts = _resolve_op_ts(event)
        ingest_ts = str(event.get('ingest_ts') or source_ts)
        lags.append(int((parse_ts(ingest_ts) - parse_ts(source_ts)).total_seconds()))
        seq_values.append(_coerce_int(event.get('source_seq', 0)))
        log_pos = event.get('log_pos')
        if isinstance(log_pos, int):
            log_positions.append(log_pos)
    lags_sorted = sorted(lags)
    seq_sorted = sorted(seq_values)
    metrics = {
        'events_total': len(normalized),
        'ops': op_counts,
        'tables': table_counts,
        'lag_seconds': {
            'min': lags_sorted[0],
            'max': lags_sorted[-1],
            'avg': sum(lags_sorted) / float(len(lags_sorted)),
        },
        'source_seq': {
            'min': seq_sorted[0],
            'max': seq_sorted[-1],
            'monotonic': seq_values == sorted(seq_values),
        },
        'log_pos': {
            'max': max(log_positions) if log_positions else None,
        },
    }
    if binlog_counts:
        metrics['binlog'] = {
            'files': binlog_counts,
        }
    return metrics


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_op(value: object) -> str:
    if value is None:
        raise ValueError('cdc op is required')
    op_raw = str(value).strip().lower()
    op = _ALLOWED_OPS.get(op_raw)
    if op is None:
        raise ValueError(f'unsupported cdc op: {value!r}')
    return op


def _resolve_op_ts(event: Mapping[str, object]) -> str:
    for key in ('op_ts', 'source_ts', 'ts'):
        value = event.get(key)
        if value:
            return str(value)
    raise ValueError('cdc event missing op_ts/source_ts')


def _coerce_int(value: object, default: int = 0) -> int:
    if value is None:
        return default
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    return default

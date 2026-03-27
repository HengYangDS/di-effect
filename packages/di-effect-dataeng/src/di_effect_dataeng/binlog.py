"""Binlog CDC helpers.

Responsibility: Normalize binlog records into CDC event shapes.
Usage: Use to adapt binlog streams for ingestion.
Boundary: Does not connect to databases.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BINLOG_SEQ_MULTIPLIER',
    'binlog_events_to_cdc',
    'read_binlog_jsonl',
]

# ============================================================================
# Types and Constants
# ============================================================================

Event = Dict[str, object]

BINLOG_SEQ_MULTIPLIER = 1_000_000
_BINLOG_EVENT_MAP = {
    'write_rows': 'c',
    'update_rows': 'u',
    'delete_rows': 'd',
    'insert': 'c',
    'update': 'u',
    'delete': 'd',
}

# ============================================================================
# Public API
# ============================================================================


def read_binlog_jsonl(path: Path, *, encoding: str = 'utf-8') -> List[Mapping[str, object]]:
    """Read JSONL binlog records from a file.

    Args:
        path (Path): Filesystem path.
        encoding (str): Input encoding.

    Returns:
        List[Mapping[str, object]]: Computed result.
    """
    events = []
    for line in path.read_text(encoding=encoding).splitlines():
        if not line.strip():
            continue
        events.append(json.loads(line))
    return events


def binlog_events_to_cdc(
    events: Iterable[Mapping[str, object]],
    *,
    pk_spec: object,
    ingest_lag_s: int = 1,
    seq_multiplier: int = BINLOG_SEQ_MULTIPLIER,
) -> List[Event]:
    """Normalize binlog row events into CDC events.

    Args:
        events (Iterable[Mapping[str, object]]): Input events.
        pk_spec (object): Input pk spec.
        ingest_lag_s (int): Input ingest lag s.
        seq_multiplier (int): Input seq multiplier.

    Returns:
        List[Event]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    output: List[Event] = []
    for event in events:
        event_type = event.get('event') or event.get('type')
        if not event_type:
            raise ValueError('binlog event missing event/type')
        op = _BINLOG_EVENT_MAP.get(str(event_type).strip().lower())
        if op is None:
            raise ValueError(f'Unsupported binlog event: {event_type}')
        table = event.get('table')
        if table is None:
            raise ValueError('binlog event missing table')
        table_name = normalize_non_empty_str(table, field='binlog table')
        pk_fields = _resolve_pk_fields(pk_spec, table_name)
        source_ts = _resolve_source_ts(event)
        ingest_ts = _resolve_ingest_ts(event, source_ts=source_ts, ingest_lag_s=ingest_lag_s)
        base_seq = _resolve_base_seq(event, multiplier=seq_multiplier)
        rows_raw = event.get('rows')
        rows: Iterable[Mapping[str, object]] = []
        if isinstance(rows_raw, (list, tuple)):
            rows = rows_raw
        for idx, row in enumerate(rows):
            after = row.get('after')
            before = row.get('before')
            pk_source = after if after is not None else before
            if pk_source is None or not isinstance(pk_source, Mapping):
                raise ValueError('binlog row missing primary key payload')
            output.append(
                {
                    'pk': _build_pk(pk_source, pk_fields),
                    'op': op,
                    'source_ts': source_ts,
                    'source_seq': base_seq + idx,
                    'ingest_ts': ingest_ts,
                    'payload': after,
                    'table': table_name,
                    'log_pos': event.get('log_pos'),
                    'binlog_file': event.get('binlog_file'),
                    'server_id': event.get('server_id'),
                    'gtid': event.get('gtid'),
                }
            )
    return output


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_ts(value: str) -> datetime:
    """Parse ts.

    Args:
        value (str): Input value.

    Returns:
        datetime: Computed result.
    """
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%S').replace(tzinfo=timezone.utc)


def _shift_ts(value: str, seconds: int) -> str:
    """Shift timestamp.

    Args:
        value (str): Input value.
        seconds (int): Input seconds.

    Returns:
        str: Computed result.
    """
    return (_parse_ts(value) + timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%S')


def _resolve_source_ts(event: Mapping[str, object]) -> str:
    """Resolve source ts.

    Args:
        event (Mapping[str, object]): Input event.

    Returns:
        str: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    value = event.get('source_ts')
    if value:
        return str(value)
    raise ValueError('binlog event missing source_ts')


def _normalize_pk_fields(value: object) -> Tuple[str, ...]:
    """Normalize pk fields.

    Args:
        value (object): Input value.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    fields = value if isinstance(value, (list, tuple)) else (value,)
    return tuple(normalize_non_empty_str(field, field='source.pk') for field in fields)


def _resolve_pk_fields(pk_spec: object, table: str) -> Tuple[str, ...]:
    """Resolve pk fields.

    Args:
        pk_spec (object): Input pk spec.
        table (str): Input table.

    Returns:
        Tuple[str, ...]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if pk_spec is None:
        raise ValueError('source.pk is required for binlog')
    if isinstance(pk_spec, Mapping):
        if table not in pk_spec:
            raise ValueError(f'binlog event missing pk mapping for table: {table}')
        return _normalize_pk_fields(pk_spec[table])
    return _normalize_pk_fields(pk_spec)


def _build_pk(row: Mapping[str, object], fields: Sequence[str]) -> str:
    """Build pk.

    Args:
        row (Mapping[str, object]): Input row.
        fields (Sequence[str]): Input fields.

    Returns:
        str: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    parts = []
    for field in fields:
        if field not in row:
            raise ValueError(f'binlog row missing primary key field: {field}')
        parts.append(str(row[field]))
    return '|'.join(parts)


def _binlog_seq(binlog_file: str, log_pos: int, *, multiplier: int) -> int:
    """Return binlog seq.

    Args:
        binlog_file (str): Input binlog file.
        log_pos (int): Input log pos.
        multiplier (int): Input multiplier.

    Returns:
        int: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    try:
        suffix = binlog_file.rsplit('.', maxsplit=1)[-1]
        file_index = int(suffix)
    except (AttributeError, ValueError) as exc:
        raise ValueError('Invalid binlog_file format') from exc
    return int(multiplier) * file_index + int(log_pos)


def _resolve_base_seq(event: Mapping[str, object], *, multiplier: int) -> int:
    """Resolve base seq.

    Args:
        event (Mapping[str, object]): Input event.
        multiplier (int): Input multiplier.

    Returns:
        int: Computed result.
    """
    binlog_file = event.get('binlog_file')
    log_pos = event.get('log_pos')
    if binlog_file is not None and log_pos is not None:
        return _binlog_seq(str(binlog_file), _coerce_int(log_pos), multiplier=multiplier)
    if 'seq' in event:
        return _coerce_int(event.get('seq'), default=0)
    return 0


def _resolve_ingest_ts(
    event: Mapping[str, object],
    *,
    source_ts: str,
    ingest_lag_s: int,
) -> str:
    """Resolve ingest ts.

    Args:
        event (Mapping[str, object]): Input event.
        source_ts (str): Input source ts.
        ingest_lag_s (int): Input ingest lag s.

    Returns:
        str: Computed result.
    """
    ingest_ts = event.get('ingest_ts')
    if ingest_ts:
        return str(ingest_ts)
    if ingest_lag_s <= 0:
        return source_ts
    return _shift_ts(source_ts, ingest_lag_s)


def _coerce_int(value: object, default: int = 0) -> int:
    """Coerce int.

    Args:
        value (object): Input value.
        default (int): Input default.

    Returns:
        int: Computed result.
    """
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

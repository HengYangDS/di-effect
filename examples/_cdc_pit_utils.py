"""CDC/PIT utilities for data platform examples."""

import json
from datetime import datetime
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Tuple

Event = Dict[str, object]
Row = Dict[str, object]
FAR_FUTURE_TS = '2099-12-31T23:59:59'


def parse_ts(value: str) -> datetime:
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%S')


def event_sort_key(event: Mapping[str, object]) -> Tuple[str, datetime, int]:
    return (
        str(event['pk']),
        parse_ts(str(event['source_ts'])),
        int(event['source_seq']),
    )


def checkpoint_sort_key(event: Mapping[str, object]) -> Tuple[datetime, int]:
    return (
        parse_ts(str(event['source_ts'])),
        int(event['source_seq']),
    )


def payload_text(payload: object) -> str:
    if payload is None:
        return ''
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, sort_keys=True)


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
) -> Row:
    return {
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


def merge_cdc_events(events: Iterable[Event]) -> List[Row]:
    ordered = sorted(events, key=event_sort_key)
    rows: List[Row] = []
    current_index: Dict[str, int] = {}
    current_payload: Dict[str, str] = {}
    current_version: Dict[str, int] = {}
    for event in ordered:
        pk = str(event['pk'])
        op = str(event['op'])
        payload = '' if op == 'd' else payload_text(event.get('after'))
        if pk not in current_index:
            version = 1
            rows.append(
                build_zipper_row(
                    pk,
                    payload,
                    source_ts=str(event['source_ts']),
                    source_seq=int(event['source_seq']),
                    ingest_ts=str(event['ingest_ts']),
                    op=op,
                    version=version,
                    valid_to_ts=FAR_FUTURE_TS,
                    is_current=True,
                )
            )
            current_index[pk] = len(rows) - 1
            current_payload[pk] = payload
            current_version[pk] = version
            continue

        if op != 'd' and payload == current_payload[pk]:
            continue

        idx = current_index[pk]
        rows[idx]['valid_to_ts'] = str(event['source_ts'])
        rows[idx]['is_current'] = False
        version = current_version[pk] + 1
        rows.append(
            build_zipper_row(
                pk,
                payload,
                source_ts=str(event['source_ts']),
                source_seq=int(event['source_seq']),
                ingest_ts=str(event['ingest_ts']),
                op=op,
                version=version,
                valid_to_ts=FAR_FUTURE_TS,
                is_current=True,
            )
        )
        current_index[pk] = len(rows) - 1
        current_payload[pk] = payload
        current_version[pk] = version
    return rows


def build_checkpoint(events: Iterable[Event], *, table: str = 'orders') -> Dict[str, object]:
    ordered = sorted(events, key=checkpoint_sort_key)
    if not ordered:
        return {}
    last = ordered[-1]
    checkpoint = {
        'table': table,
        'last_ingest_ts': last['ingest_ts'],
        'last_source_ts': last['source_ts'],
        'last_source_seq': last['source_seq'],
    }
    extra_fields = {
        'binlog_file': 'last_binlog_file',
        'gtid': 'last_gtid',
        'log_pos': 'last_log_pos',
        'server_id': 'last_server_id',
    }
    for src_key, dst_key in extra_fields.items():
        if src_key in last:
            checkpoint[dst_key] = last[src_key]
    return checkpoint


__all__ = [
    'FAR_FUTURE_TS',
    'build_checkpoint',
    'build_zipper_row',
    'event_sort_key',
    'merge_cdc_events',
    'parse_ts',
    'payload_text',
]

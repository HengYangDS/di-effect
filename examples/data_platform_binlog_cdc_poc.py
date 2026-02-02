"""Binlog CDC -> PIT (zipper) PoC for the data platform DSL (multi-table)."""

import json
import shutil
import tempfile
from datetime import datetime
from datetime import timedelta
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.pipeline import PipelineSpec
from di_effect_data.pipeline import export_mermaid
from di_effect_data.pipeline import extract_step
from di_effect_data.pipeline import load_step
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step

from examples._cdc_pit_utils import build_checkpoint
from examples._cdc_pit_utils import merge_cdc_events
from examples._io_utils import require
from examples._io_utils import write_json
from examples._io_utils import write_jsonl

Event = Dict[str, object]
Row = Dict[str, object]
BINLOG_SEQ_MULTIPLIER = 1_000_000


def _parse_ts(value: str) -> datetime:
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%S')


def _shift_ts(value: str, seconds: int) -> str:
    return (_parse_ts(value) + timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%S')


def _binlog_seq(binlog_file: str, log_pos: int) -> int:
    try:
        suffix = binlog_file.split('.')[-1]
        file_index = int(suffix)
    except (AttributeError, ValueError) as exc:
        raise ValueError('Invalid binlog_file format') from exc
    return file_index * BINLOG_SEQ_MULTIPLIER + int(log_pos)


def _resolve_pk_field(meta: Mapping[str, object], table: str) -> str:
    pk_spec = meta.get('source.pk')
    if pk_spec is None:
        pk_spec = meta.get('pk', 'order_id')
    if isinstance(pk_spec, Mapping):
        if table not in pk_spec:
            raise ValueError(f'binlog event missing pk mapping for table: {table}')
        return str(pk_spec[table])
    return str(pk_spec)


def _build_binlog_events() -> List[Dict[str, object]]:
    return [
        {
            'event': 'write_rows',
            'table': 'orders',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 100,
            'ts': '2026-01-01T09:00:00',
            'gtid': 'uuid:1',
            'rows': [
                {
                    'before': None,
                    'after': {'order_id': 1, 'amount': 10.0, 'status': 'new'},
                }
            ],
        },
        {
            'event': 'write_rows',
            'table': 'customers',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 110,
            'ts': '2026-01-01T09:02:00',
            'gtid': 'uuid:1-1',
            'rows': [
                {
                    'before': None,
                    'after': {'customer_id': 10, 'name': 'Acme', 'status': 'new'},
                }
            ],
        },
        {
            'event': 'update_rows',
            'table': 'orders',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 120,
            'ts': '2026-01-01T09:05:00',
            'gtid': 'uuid:2',
            'rows': [
                {
                    'before': {'order_id': 1, 'amount': 10.0, 'status': 'new'},
                    'after': {'order_id': 1, 'amount': 10.0, 'status': 'filled'},
                }
            ],
        },
        {
            'event': 'write_rows',
            'table': 'orders',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 140,
            'ts': '2026-01-01T10:00:00',
            'gtid': 'uuid:3',
            'rows': [
                {
                    'before': None,
                    'after': {'order_id': 2, 'amount': 15.5, 'status': 'pending'},
                }
            ],
        },
        {
            'event': 'update_rows',
            'table': 'customers',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000002',
            'log_pos': 70,
            'ts': '2026-01-01T10:05:00',
            'gtid': 'uuid:3-1',
            'rows': [
                {
                    'before': {'customer_id': 10, 'name': 'Acme', 'status': 'new'},
                    'after': {'customer_id': 10, 'name': 'Acme', 'status': 'active'},
                }
            ],
        },
        {
            'event': 'delete_rows',
            'table': 'orders',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000002',
            'log_pos': 80,
            'ts': '2026-01-01T10:10:00',
            'gtid': 'uuid:4',
            'rows': [
                {
                    'before': {'order_id': 2, 'amount': 15.5, 'status': 'pending'},
                    'after': None,
                }
            ],
        },
    ]


def _read_binlog(meta: Mapping[str, object]) -> List[Event]:
    source_type = meta.get('source.format', 'jsonl')
    if source_type not in ('jsonl', 'binlog-jsonl'):
        raise ValueError('PoC only supports source.format=jsonl or binlog-jsonl')
    path = Path(str(require(meta, 'source.path')))
    events: List[Event] = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        payload = json.loads(line)
        event_type = payload.get('event')
        source_ts = str(payload.get('ts'))
        ingest_ts = _shift_ts(source_ts, 1)
        table = payload.get('table')
        if table is None:
            raise ValueError('binlog event missing table')
        table_name = str(table)
        pk_field = _resolve_pk_field(meta, table_name)
        binlog_file = payload.get('binlog_file')
        log_pos = payload.get('log_pos')
        server_id = payload.get('server_id')
        gtid = payload.get('gtid')
        if binlog_file is not None and log_pos is not None:
            base_seq = _binlog_seq(str(binlog_file), int(log_pos))
        elif 'seq' in payload:
            base_seq = int(payload.get('seq') or 0)
        else:
            base_seq = 0
        if event_type == 'write_rows':
            op = 'c'
        elif event_type == 'update_rows':
            op = 'u'
        elif event_type == 'delete_rows':
            op = 'd'
        else:
            raise ValueError(f'Unsupported binlog event: {event_type}')
        for idx, row in enumerate(payload.get('rows', [])):
            after = row.get('after')
            before = row.get('before')
            pk_source = after if after is not None else before
            if pk_source is None or pk_field not in pk_source:
                raise ValueError('binlog row missing primary key')
            events.append(
                {
                    'pk': str(pk_source[pk_field]),
                    'op': op,
                    'source_ts': source_ts,
                    'source_seq': base_seq + idx,
                    'ingest_ts': ingest_ts,
                    'after': after,
                    'table': table_name,
                    'log_pos': log_pos,
                    'binlog_file': binlog_file,
                    'server_id': server_id,
                    'gtid': gtid,
                }
            )
    return events


def _filter_table_events(events: Iterable[Event], table: str) -> List[Event]:
    return [event for event in events if event.get('table') == table]


def _merge_table_events(events: Iterable[Event], table: str) -> Dict[str, object]:
    table_events = _filter_table_events(events, table)
    return {
        'zipper': merge_cdc_events(table_events),
        'checkpoint': build_checkpoint(table_events, table=table),
    }


def _build_metrics(events: List[Event]) -> Dict[str, object]:
    if not events:
        return {}
    op_counts: Dict[str, int] = {'c': 0, 'u': 0, 'd': 0}
    binlog_counts: Dict[str, int] = {}
    table_counts: Dict[str, int] = {}
    lags: List[int] = []
    seq_values: List[int] = []
    log_positions: List[int] = []
    for event in events:
        op = str(event.get('op'))
        if op in op_counts:
            op_counts[op] += 1
        table = event.get('table')
        if table:
            key = str(table)
            table_counts[key] = table_counts.get(key, 0) + 1
        binlog_file = event.get('binlog_file')
        if binlog_file:
            key = str(binlog_file)
            binlog_counts[key] = binlog_counts.get(key, 0) + 1
        source_ts = str(event.get('source_ts'))
        ingest_ts = str(event.get('ingest_ts'))
        lags.append(int((_parse_ts(ingest_ts) - _parse_ts(source_ts)).total_seconds()))
        seq_values.append(int(event.get('source_seq', 0)))
        log_pos = event.get('log_pos')
        if isinstance(log_pos, int):
            log_positions.append(log_pos)
    lags_sorted = sorted(lags)
    seq_sorted = sorted(seq_values)
    metrics = {
        'events_total': len(events),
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


def _checkpoint_key(checkpoint: Mapping[str, object]) -> Tuple[datetime, int]:
    if not checkpoint:
        return (datetime.min, 0)
    ts = _parse_ts(str(checkpoint.get('last_source_ts')))
    seq = int(checkpoint.get('last_source_seq', 0))
    return ts, seq


def _checkpoint_consistency(
    *,
    stream_checkpoint: Mapping[str, object],
    orders_checkpoint: Mapping[str, object],
    customers_checkpoint: Mapping[str, object],
) -> Dict[str, object]:
    stream_key = _checkpoint_key(stream_checkpoint)
    orders_key = _checkpoint_key(orders_checkpoint)
    customers_key = _checkpoint_key(customers_checkpoint)
    max_table = max(orders_key, customers_key)
    return {
        'stream_ge_orders': stream_key >= orders_key,
        'stream_ge_customers': stream_key >= customers_key,
        'stream_eq_max_table': stream_key == max_table,
    }


def _write_dolphindb(meta: Mapping[str, object], rows: List[Row]) -> int:
    path = Path(str(require(meta, 'sink.path')))
    payload = {
        'database': meta.get('sink.database'),
        'table': meta.get('sink.table'),
        'rows': rows,
    }
    write_json(path, payload)
    return len(rows)


def _write_file(meta: Mapping[str, object], payload: object) -> int:
    path = Path(str(require(meta, 'sink.path')))
    write_json(path, payload)
    return 1


def _build_io_manager() -> IOManager:
    manager = IOManager()
    manager.register_source('binlog', _read_binlog)
    manager.register_sink('dolphindb', _write_dolphindb)
    manager.register_sink('file', _write_file)
    return manager


@step(name='route_events', inputs=('cdc_events',), outputs=('routed_events',))
def route_events(events: List[Event]) -> Dict[str, List[Event]]:
    return {
        'orders': _filter_table_events(events, 'orders'),
        'customers': _filter_table_events(events, 'customers'),
    }


@step(name='merge_orders_zipper', inputs=('routed_events',), outputs=('orders_merge',))
def merge_orders_zipper(routed: Mapping[str, List[Event]]) -> Dict[str, object]:
    return _merge_table_events(routed.get('orders', []), 'orders')


@step(name='merge_customers_zipper', inputs=('routed_events',), outputs=('customers_merge',))
def merge_customers_zipper(routed: Mapping[str, List[Event]]) -> Dict[str, object]:
    return _merge_table_events(routed.get('customers', []), 'customers')


def _select_zipper(payload: Mapping[str, object]) -> List[Row]:
    return list(payload.get('zipper') or [])


def _select_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    return dict(payload.get('checkpoint') or {})


@step(name='select_orders_zipper', inputs=('orders_merge',), outputs=('orders_zipper',))
def select_orders_zipper(payload: Mapping[str, object]) -> List[Row]:
    return _select_zipper(payload)


@step(name='select_orders_checkpoint', inputs=('orders_merge',), outputs=('orders_checkpoint',))
def select_orders_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    return _select_checkpoint(payload)


@step(name='select_customers_zipper', inputs=('customers_merge',), outputs=('customers_zipper',))
def select_customers_zipper(payload: Mapping[str, object]) -> List[Row]:
    return _select_zipper(payload)


@step(name='select_customers_checkpoint', inputs=('customers_merge',), outputs=('customers_checkpoint',))
def select_customers_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    return _select_checkpoint(payload)


@step(name='select_metrics', inputs=('cdc_events',), outputs=('cdc_metrics',))
def select_metrics(events: List[Event]) -> Dict[str, object]:
    return _build_metrics(events)


@step(name='select_stream_checkpoint', inputs=('cdc_events',), outputs=('stream_checkpoint',))
def select_stream_checkpoint(events: List[Event]) -> Dict[str, object]:
    return build_checkpoint(events, table='binlog')


def build_binlog_cdc_poc(base_dir: Path) -> PipelineSpec:
    binlog_path = base_dir / 'binlog.jsonl'
    write_jsonl(binlog_path, _build_binlog_events())
    source = {
        'type': 'binlog',
        'path': str(binlog_path),
        'format': 'binlog-jsonl',
        'pk': {'orders': 'order_id', 'customers': 'customer_id'},
    }
    sink_orders_zipper = {
        'type': 'dolphindb',
        'database': 'dfs://ods',
        'table': 'orders_zipper',
        'path': str(base_dir / 'orders_zipper.json'),
    }
    sink_customers_zipper = {
        'type': 'dolphindb',
        'database': 'dfs://ods',
        'table': 'customers_zipper',
        'path': str(base_dir / 'customers_zipper.json'),
    }
    sink_orders_checkpoint = {
        'type': 'file',
        'path': str(base_dir / 'cdc_checkpoint_orders.json'),
        'format': 'json',
    }
    sink_customers_checkpoint = {
        'type': 'file',
        'path': str(base_dir / 'cdc_checkpoint_customers.json'),
        'format': 'json',
    }
    sink_stream_checkpoint = {
        'type': 'file',
        'path': str(base_dir / 'cdc_checkpoint_stream.json'),
        'format': 'json',
    }
    sink_metrics = {
        'type': 'file',
        'path': str(base_dir / 'cdc_metrics.json'),
        'format': 'json',
    }

    extract = extract_step(
        name='extract_binlog',
        source=source,
        outputs=('cdc_events',),
        metadata={
            'checkpoint.key': 'orders:binlog',
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(base_dir / 'cdc_checkpoint_orders.json'),
        },
    )
    load_orders_zipper = load_step(
        name='load_orders_zipper',
        inputs=('orders_zipper',),
        sink=sink_orders_zipper,
    )
    load_customers_zipper = load_step(
        name='load_customers_zipper',
        inputs=('customers_zipper',),
        sink=sink_customers_zipper,
    )
    load_orders_checkpoint = load_step(
        name='load_orders_checkpoint',
        inputs=('orders_checkpoint',),
        sink=sink_orders_checkpoint,
    )
    load_customers_checkpoint = load_step(
        name='load_customers_checkpoint',
        inputs=('customers_checkpoint',),
        sink=sink_customers_checkpoint,
    )
    load_stream_checkpoint = load_step(
        name='load_stream_checkpoint',
        inputs=('stream_checkpoint',),
        sink=sink_stream_checkpoint,
    )
    load_metrics = load_step(
        name='load_metrics',
        inputs=('cdc_metrics',),
        sink=sink_metrics,
    )

    return (
        pipeline(
            'orders_binlog_cdc_pit',
            metadata={
                'backfill.window': '2026-01-01/2026-01-02',
                'partition.granularity': 'day',
            },
        )
        .steps(
            extract,
            route_events,
            merge_orders_zipper,
            merge_customers_zipper,
            select_orders_zipper,
            select_orders_checkpoint,
            select_customers_zipper,
            select_customers_checkpoint,
            select_metrics,
            select_stream_checkpoint,
            load_orders_zipper,
            load_customers_zipper,
            load_orders_checkpoint,
            load_customers_checkpoint,
            load_stream_checkpoint,
            load_metrics,
        )
        .edges(
            ('extract_binlog', 'select_metrics'),
            ('extract_binlog', 'select_stream_checkpoint'),
            ('extract_binlog', 'route_events'),
            ('route_events', 'merge_orders_zipper'),
            ('route_events', 'merge_customers_zipper'),
            ('merge_orders_zipper', 'select_orders_zipper'),
            ('merge_orders_zipper', 'select_orders_checkpoint'),
            ('merge_customers_zipper', 'select_customers_zipper'),
            ('merge_customers_zipper', 'select_customers_checkpoint'),
            ('select_orders_zipper', 'load_orders_zipper'),
            ('select_customers_zipper', 'load_customers_zipper'),
            ('select_orders_checkpoint', 'load_orders_checkpoint'),
            ('select_customers_checkpoint', 'load_customers_checkpoint'),
            ('select_stream_checkpoint', 'load_stream_checkpoint'),
            ('select_metrics', 'load_metrics'),
        )
        .build()
    )


def run_binlog_cdc_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        io_manager = _build_io_manager()
        spec = build_binlog_cdc_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        zipper_path = base_dir / 'orders_zipper.json'
        customers_zipper_path = base_dir / 'customers_zipper.json'
        orders_checkpoint_path = base_dir / 'cdc_checkpoint_orders.json'
        customers_checkpoint_path = base_dir / 'cdc_checkpoint_customers.json'
        stream_checkpoint_path = base_dir / 'cdc_checkpoint_stream.json'
        metrics_path = base_dir / 'cdc_metrics.json'
        orders_zipper_rows = result.datasets.get('orders_zipper') or []
        customers_zipper_rows = result.datasets.get('customers_zipper') or []
        metrics = result.datasets.get('cdc_metrics') or {}
        orders_checkpoint = result.datasets.get('orders_checkpoint') or {}
        customers_checkpoint = result.datasets.get('customers_checkpoint') or {}
        stream_checkpoint = result.datasets.get('stream_checkpoint') or {}
        checkpoint_consistency = _checkpoint_consistency(
            stream_checkpoint=stream_checkpoint,
            orders_checkpoint=orders_checkpoint,
            customers_checkpoint=customers_checkpoint,
        )
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(result.datasets.get('cdc_events') or []),
            'zipper_rows': {
                'orders': len(orders_zipper_rows),
                'customers': len(customers_zipper_rows),
            },
            'metrics': metrics,
            'checkpoints': {
                'orders': orders_checkpoint,
                'customers': customers_checkpoint,
                'stream': stream_checkpoint,
            },
            'checkpoint_consistency': checkpoint_consistency,
            'rows_out': {
                'load_orders_zipper': result.results.get('load_orders_zipper'),
                'load_customers_zipper': result.results.get('load_customers_zipper'),
                'load_orders_checkpoint': result.results.get('load_orders_checkpoint'),
                'load_customers_checkpoint': result.results.get('load_customers_checkpoint'),
                'load_stream_checkpoint': result.results.get('load_stream_checkpoint'),
                'load_metrics': result.results.get('load_metrics'),
            },
            'sinks_written': {
                'orders_zipper': zipper_path.exists(),
                'customers_zipper': customers_zipper_path.exists(),
                'orders_checkpoint': orders_checkpoint_path.exists(),
                'customers_checkpoint': customers_checkpoint_path.exists(),
                'stream_checkpoint': stream_checkpoint_path.exists(),
                'metrics': metrics_path.exists(),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def build_binlog_cdc_payload() -> Dict[str, object]:
    payload = run_binlog_cdc_etl()
    payload['steps'] = (
        'extract_binlog',
        'route_events',
        'merge_orders_zipper',
        'merge_customers_zipper',
        'select_orders_zipper',
        'select_orders_checkpoint',
        'select_customers_zipper',
        'select_customers_checkpoint',
        'select_metrics',
        'select_stream_checkpoint',
        'load_orders_zipper',
        'load_customers_zipper',
        'load_orders_checkpoint',
        'load_customers_checkpoint',
        'load_stream_checkpoint',
        'load_metrics',
    )
    return payload


if __name__ == '__main__':
    payload = build_binlog_cdc_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('zipper_rows:', payload['zipper_rows'])
    print('metrics:', payload['metrics'])
    print('checkpoints:', payload['checkpoints'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])

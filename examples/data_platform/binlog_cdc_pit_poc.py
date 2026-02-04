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
from di_effect_dataeng.io_connectors import register_dolphindb_io
from di_effect_dataeng.io_connectors import register_file_io

from di_effect_data.cdc import build_checkpoint
from di_effect_data.cdc import compute_cdc_metrics
from di_effect_data.cdc import merge_cdc_events
from examples.data_platform._io_utils import require
from examples.data_platform._io_utils import write_jsonl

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
        pk_spec = meta.get('pk', 'bar_id')
    if isinstance(pk_spec, Mapping):
        if table not in pk_spec:
            raise ValueError(f"binlog event missing pk mapping for table: {table}")
        return str(pk_spec[table])
    return str(pk_spec)


def _build_binlog_events() -> List[Dict[str, object]]:
    return [
        {
            'event': 'write_rows',
            'table': 'daily_bars',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 100,
            'ts': '2026-01-02T09:00:00',
            'gtid': 'uuid:1',
            'rows': [
                {
                    'before': None,
                    'after': {
                        'bar_id': '2026-01-02|600000.SH',
                        'symbol': '600000.SH',
                        'trade_date': '2026-01-02',
                        'close': 10.0,
                        'volume': 1_000_000,
                    },
                }
            ],
        },
        {
            'event': 'write_rows',
            'table': 'fundamentals',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 110,
            'ts': '2026-01-02T09:02:00',
            'gtid': 'uuid:1-1',
            'rows': [
                {
                    'before': None,
                    'after': {
                        'report_id': '2025Q4|600000.SH',
                        'symbol': '600000.SH',
                        'report_date': '2025-12-31',
                        'eps': 1.2,
                        'roe': 0.15,
                    },
                }
            ],
        },
        {
            'event': 'update_rows',
            'table': 'daily_bars',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 120,
            'ts': '2026-01-02T09:05:00',
            'gtid': 'uuid:2',
            'rows': [
                {
                    'before': {
                        'bar_id': '2026-01-02|600000.SH',
                        'symbol': '600000.SH',
                        'trade_date': '2026-01-02',
                        'close': 10.0,
                        'volume': 1_000_000,
                    },
                    'after': {
                        'bar_id': '2026-01-02|600000.SH',
                        'symbol': '600000.SH',
                        'trade_date': '2026-01-02',
                        'close': 10.2,
                        'volume': 1_050_000,
                    },
                }
            ],
        },
        {
            'event': 'write_rows',
            'table': 'daily_bars',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000001',
            'log_pos': 140,
            'ts': '2026-01-02T10:00:00',
            'gtid': 'uuid:3',
            'rows': [
                {
                    'before': None,
                    'after': {
                        'bar_id': '2026-01-02|000001.SZ',
                        'symbol': '000001.SZ',
                        'trade_date': '2026-01-02',
                        'close': 13.5,
                        'volume': 900_000,
                    },
                }
            ],
        },
        {
            'event': 'update_rows',
            'table': 'fundamentals',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000002',
            'log_pos': 70,
            'ts': '2026-01-02T10:05:00',
            'gtid': 'uuid:3-1',
            'rows': [
                {
                    'before': {
                        'report_id': '2025Q4|600000.SH',
                        'symbol': '600000.SH',
                        'report_date': '2025-12-31',
                        'eps': 1.2,
                        'roe': 0.15,
                    },
                    'after': {
                        'report_id': '2025Q4|600000.SH',
                        'symbol': '600000.SH',
                        'report_date': '2025-12-31',
                        'eps': 1.25,
                        'roe': 0.16,
                    },
                }
            ],
        },
        {
            'event': 'delete_rows',
            'table': 'daily_bars',
            'server_id': 11,
            'binlog_file': 'mysql-bin.000002',
            'log_pos': 80,
            'ts': '2026-01-02T10:10:00',
            'gtid': 'uuid:4',
            'rows': [
                {
                    'before': {
                        'bar_id': '2026-01-02|000001.SZ',
                        'symbol': '000001.SZ',
                        'trade_date': '2026-01-02',
                        'close': 13.5,
                        'volume': 900_000,
                    },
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
            raise ValueError(f"Unsupported binlog event: {event_type}")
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


def _checkpoint_key(checkpoint: Mapping[str, object]) -> Tuple[datetime, int]:
    if not checkpoint:
        return (datetime.min, 0)
    ts = _parse_ts(str(checkpoint.get('last_source_ts')))
    seq = int(checkpoint.get('last_source_seq', 0))
    return ts, seq


def _checkpoint_consistency(
    *,
    stream_checkpoint: Mapping[str, object],
    bars_checkpoint: Mapping[str, object],
    fundamentals_checkpoint: Mapping[str, object],
) -> Dict[str, object]:
    stream_key = _checkpoint_key(stream_checkpoint)
    bars_key = _checkpoint_key(bars_checkpoint)
    fundamentals_key = _checkpoint_key(fundamentals_checkpoint)
    max_table = max(bars_key, fundamentals_key)
    return {
        'stream_ge_bars': stream_key >= bars_key,
        'stream_ge_fundamentals': stream_key >= fundamentals_key,
        'stream_eq_max_table': stream_key == max_table,
    }


def _build_io_manager() -> IOManager:
    manager = IOManager()
    manager.register_source('binlog', _read_binlog)
    register_dolphindb_io(manager)
    register_file_io(manager)
    return manager


@step(name='route_events', inputs=('cdc_events',), outputs=('routed_events',))
def route_events(events: List[Event]) -> Dict[str, List[Event]]:
    return {
        'daily_bars': _filter_table_events(events, 'daily_bars'),
        'fundamentals': _filter_table_events(events, 'fundamentals'),
    }


@step(name='merge_daily_bars_zipper', inputs=('routed_events',), outputs=('bars_merge',))
def merge_daily_bars_zipper(routed: Mapping[str, List[Event]]) -> Dict[str, object]:
    return _merge_table_events(routed.get('daily_bars', []), 'daily_bars')


@step(name='merge_fundamentals_zipper', inputs=('routed_events',), outputs=('fundamentals_merge',))
def merge_fundamentals_zipper(routed: Mapping[str, List[Event]]) -> Dict[str, object]:
    return _merge_table_events(routed.get('fundamentals', []), 'fundamentals')


def _select_zipper(payload: Mapping[str, object]) -> List[Row]:
    return list(payload.get('zipper') or [])


def _select_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    return dict(payload.get('checkpoint') or {})


@step(name='select_daily_bars_zipper', inputs=('bars_merge',), outputs=('daily_bars_zipper',))
def select_daily_bars_zipper(payload: Mapping[str, object]) -> List[Row]:
    return _select_zipper(payload)


@step(name='select_daily_bars_checkpoint', inputs=('bars_merge',), outputs=('daily_bars_checkpoint',))
def select_daily_bars_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    return _select_checkpoint(payload)


@step(name='select_fundamentals_zipper', inputs=('fundamentals_merge',), outputs=('fundamentals_zipper',))
def select_fundamentals_zipper(payload: Mapping[str, object]) -> List[Row]:
    return _select_zipper(payload)


@step(name='select_fundamentals_checkpoint', inputs=('fundamentals_merge',), outputs=('fundamentals_checkpoint',))
def select_fundamentals_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    return _select_checkpoint(payload)


@step(name='select_metrics', inputs=('cdc_events',), outputs=('cdc_metrics',))
def select_metrics(events: List[Event]) -> Dict[str, object]:
    return compute_cdc_metrics(events)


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
        'pk': {'daily_bars': 'bar_id', 'fundamentals': 'report_id'},
    }
    sink_bars_zipper = {
        'type': 'dolphindb',
        'database': 'dfs://ods',
        'table': 'a_share_daily_bars_zipper',
        'path': str(base_dir / 'a_share_daily_bars_zipper.json'),
    }
    sink_fundamentals_zipper = {
        'type': 'dolphindb',
        'database': 'dfs://ods',
        'table': 'a_share_fundamentals_zipper',
        'path': str(base_dir / 'a_share_fundamentals_zipper.json'),
    }
    sink_bars_checkpoint = {
        'type': 'file',
        'path': str(base_dir / 'cdc_checkpoint_daily_bars.json'),
        'format': 'json',
    }
    sink_fundamentals_checkpoint = {
        'type': 'file',
        'path': str(base_dir / 'cdc_checkpoint_fundamentals.json'),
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
            'checkpoint.key': 'a_share_daily_bars:binlog',
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(base_dir / 'cdc_checkpoint_daily_bars.json'),
        },
    )
    load_bars_zipper = load_step(
        name='load_daily_bars_zipper',
        inputs=('daily_bars_zipper',),
        sink=sink_bars_zipper,
    )
    load_fundamentals_zipper = load_step(
        name='load_fundamentals_zipper',
        inputs=('fundamentals_zipper',),
        sink=sink_fundamentals_zipper,
    )
    load_bars_checkpoint = load_step(
        name='load_daily_bars_checkpoint',
        inputs=('daily_bars_checkpoint',),
        sink=sink_bars_checkpoint,
    )
    load_fundamentals_checkpoint = load_step(
        name='load_fundamentals_checkpoint',
        inputs=('fundamentals_checkpoint',),
        sink=sink_fundamentals_checkpoint,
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
            'a_share_binlog_cdc_pit',
            metadata={
                'backfill.window': '2026-01-01/2026-01-02',
                'partition.granularity': 'day',
            },
        )
        .steps(
            extract,
            route_events,
            merge_daily_bars_zipper,
            merge_fundamentals_zipper,
            select_daily_bars_zipper,
            select_daily_bars_checkpoint,
            select_fundamentals_zipper,
            select_fundamentals_checkpoint,
            select_metrics,
            select_stream_checkpoint,
            load_bars_zipper,
            load_fundamentals_zipper,
            load_bars_checkpoint,
            load_fundamentals_checkpoint,
            load_stream_checkpoint,
            load_metrics,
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
        bars_zipper_path = base_dir / 'a_share_daily_bars_zipper.json'
        fundamentals_zipper_path = base_dir / 'a_share_fundamentals_zipper.json'
        bars_checkpoint_path = base_dir / 'cdc_checkpoint_daily_bars.json'
        fundamentals_checkpoint_path = base_dir / 'cdc_checkpoint_fundamentals.json'
        stream_checkpoint_path = base_dir / 'cdc_checkpoint_stream.json'
        metrics_path = base_dir / 'cdc_metrics.json'
        bars_zipper_rows = result.datasets.get('daily_bars_zipper') or []
        fundamentals_zipper_rows = result.datasets.get('fundamentals_zipper') or []
        metrics = result.datasets.get('cdc_metrics') or {}
        bars_checkpoint = result.datasets.get('daily_bars_checkpoint') or {}
        fundamentals_checkpoint = result.datasets.get('fundamentals_checkpoint') or {}
        stream_checkpoint = result.datasets.get('stream_checkpoint') or {}
        checkpoint_consistency = _checkpoint_consistency(
            stream_checkpoint=stream_checkpoint,
            bars_checkpoint=bars_checkpoint,
            fundamentals_checkpoint=fundamentals_checkpoint,
        )
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(result.datasets.get('cdc_events') or []),
            'zipper_rows': {
                'daily_bars': len(bars_zipper_rows),
                'fundamentals': len(fundamentals_zipper_rows),
            },
            'metrics': metrics,
            'checkpoints': {
                'daily_bars': bars_checkpoint,
                'fundamentals': fundamentals_checkpoint,
                'stream': stream_checkpoint,
            },
            'checkpoint_consistency': checkpoint_consistency,
            'rows_out': {
                'load_daily_bars_zipper': result.results.get('load_daily_bars_zipper'),
                'load_fundamentals_zipper': result.results.get('load_fundamentals_zipper'),
                'load_daily_bars_checkpoint': result.results.get('load_daily_bars_checkpoint'),
                'load_fundamentals_checkpoint': result.results.get('load_fundamentals_checkpoint'),
                'load_stream_checkpoint': result.results.get('load_stream_checkpoint'),
                'load_metrics': result.results.get('load_metrics'),
            },
            'sinks_written': {
                'daily_bars_zipper': bars_zipper_path.exists(),
                'fundamentals_zipper': fundamentals_zipper_path.exists(),
                'daily_bars_checkpoint': bars_checkpoint_path.exists(),
                'fundamentals_checkpoint': fundamentals_checkpoint_path.exists(),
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
        'merge_daily_bars_zipper',
        'merge_fundamentals_zipper',
        'select_daily_bars_zipper',
        'select_daily_bars_checkpoint',
        'select_fundamentals_zipper',
        'select_fundamentals_checkpoint',
        'select_metrics',
        'select_stream_checkpoint',
        'load_daily_bars_zipper',
        'load_fundamentals_zipper',
        'load_daily_bars_checkpoint',
        'load_fundamentals_checkpoint',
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

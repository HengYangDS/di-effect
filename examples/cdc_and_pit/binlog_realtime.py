"""Binlog CDC -> PIT (zipper) PoC for the data platform DSL (multi-table)."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_data.cdc.checkpoint import build_checkpoint
from di_effect_data.cdc.metrics import compute_cdc_metrics
from di_effect_data.cdc.zipper import merge_cdc_events
from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.io_spec.files import file_sink
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_dataeng.io_connectors.registry import register_binlog_io
from di_effect_dataeng.io_connectors.registry import register_dolphindb_io
from di_effect_dataeng.io_connectors.registry import register_file_io
from examples.solutions.data_platform._shared._io_utils import write_jsonl
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

Event = Dict[str, object]
Row = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_binlog_cdc_poc(base_dir: Path) -> PipelineSpec:
    """Build the binlog CDC PIT pipeline spec rooted at the provided base directory."""
    return _build_binlog_cdc_poc(base_dir)


# ============================================================================
# Helpers
# ============================================================================


def _parse_ts(value: str) -> datetime:
    """Parse ts."""
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%S').replace(tzinfo=timezone.utc)


def _build_binlog_events() -> List[Dict[str, object]]:
    """Build binlog events."""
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


def _filter_table_events(events: Iterable[Event], table: str) -> List[Event]:
    """Filter table events."""
    return [event for event in events if event.get('table') == table]


def _merge_table_events(events: Iterable[Event], table: str) -> Dict[str, object]:
    """Merge table events."""
    table_events = _filter_table_events(events, table)
    return {
        'zipper': merge_cdc_events(table_events),
        'checkpoint': build_checkpoint(table_events, table=table),
    }


def _checkpoint_key(checkpoint: Mapping[str, object]) -> Tuple[datetime, int]:
    """Build checkpoint key."""
    if not checkpoint:
        return (datetime.min.replace(tzinfo=timezone.utc), 0)
    ts = _parse_ts(str(checkpoint.get('last_source_ts')))
    seq = int(checkpoint.get('last_source_seq', 0))
    return ts, seq


def _checkpoint_consistency(
    *,
    stream_checkpoint: Mapping[str, object],
    bars_checkpoint: Mapping[str, object],
    fundamentals_checkpoint: Mapping[str, object],
) -> Dict[str, object]:
    """Build checkpoint consistency."""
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
    """Build io manager."""
    manager = IOManager()
    register_binlog_io(manager)
    register_dolphindb_io(manager)
    register_file_io(manager)
    return manager


@step(name='route_events', inputs=('cdc_events',), outputs=('routed_events',))
def _route_events(events: List[Event]) -> Dict[str, List[Event]]:
    return {
        'daily_bars': _filter_table_events(events, 'daily_bars'),
        'fundamentals': _filter_table_events(events, 'fundamentals'),
    }


@step(name='merge_daily_bars_zipper', inputs=('routed_events',), outputs=('bars_merge',))
def _merge_daily_bars_zipper(routed: Mapping[str, List[Event]]) -> Dict[str, object]:
    return _merge_table_events(routed.get('daily_bars', []), 'daily_bars')


@step(name='merge_fundamentals_zipper', inputs=('routed_events',), outputs=('fundamentals_merge',))
def _merge_fundamentals_zipper(routed: Mapping[str, List[Event]]) -> Dict[str, object]:
    return _merge_table_events(routed.get('fundamentals', []), 'fundamentals')


def _select_zipper(payload: Mapping[str, object]) -> List[Row]:
    """Select zipper."""
    return list(payload.get('zipper') or [])


def _select_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    """Select checkpoint."""
    return dict(payload.get('checkpoint') or {})


@step(name='select_daily_bars_zipper', inputs=('bars_merge',), outputs=('daily_bars_zipper',))
def _select_daily_bars_zipper(payload: Mapping[str, object]) -> List[Row]:
    return _select_zipper(payload)


@step(
    name='select_daily_bars_checkpoint', inputs=('bars_merge',), outputs=('daily_bars_checkpoint',)
)
def _select_daily_bars_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    return _select_checkpoint(payload)


@step(
    name='select_fundamentals_zipper',
    inputs=('fundamentals_merge',),
    outputs=('fundamentals_zipper',),
)
def _select_fundamentals_zipper(payload: Mapping[str, object]) -> List[Row]:
    return _select_zipper(payload)


@step(
    name='select_fundamentals_checkpoint',
    inputs=('fundamentals_merge',),
    outputs=('fundamentals_checkpoint',),
)
def _select_fundamentals_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    return _select_checkpoint(payload)


@step(name='select_metrics', inputs=('cdc_events',), outputs=('cdc_metrics',))
def _select_metrics(events: List[Event]) -> Dict[str, object]:
    return compute_cdc_metrics(events)


@step(name='select_stream_checkpoint', inputs=('cdc_events',), outputs=('stream_checkpoint',))
def _select_stream_checkpoint(events: List[Event]) -> Dict[str, object]:
    return build_checkpoint(events, table='binlog')


def _build_binlog_cdc_poc(base_dir: Path) -> PipelineSpec:
    run_context = build_run_context(
        trade_date='2026-01-02',
        run_id='run_2026-01-02_binlog',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    binlog_path = base_dir / 'binlog.jsonl'
    write_jsonl(binlog_path, _build_binlog_events())
    source = {
        'type': 'binlog',
        'path': str(binlog_path),
        'format': 'binlog-jsonl',
        'pk': {'daily_bars': 'bar_id', 'fundamentals': 'report_id'},
    }
    sink_bars_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_daily_bars_zipper',
        path=str(base_dir / 'a_share_daily_bars_zipper.json'),
    )
    sink_fundamentals_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_fundamentals_zipper',
        path=str(base_dir / 'a_share_fundamentals_zipper.json'),
    )
    sink_bars_checkpoint = file_sink(
        path=str(base_dir / 'cdc_checkpoint_daily_bars.json'),
        fmt='json',
    )
    sink_fundamentals_checkpoint = file_sink(
        path=str(base_dir / 'cdc_checkpoint_fundamentals.json'),
        fmt='json',
    )
    sink_stream_checkpoint = file_sink(
        path=str(base_dir / 'cdc_checkpoint_stream.json'),
        fmt='json',
    )
    sink_metrics = file_sink(path=str(base_dir / 'cdc_metrics.json'), fmt='json')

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
            run_context=run_context,
            require_run_context=True,
        )
        .steps(
            extract,
            _route_events,
            _merge_daily_bars_zipper,
            _merge_fundamentals_zipper,
            _select_daily_bars_zipper,
            _select_daily_bars_checkpoint,
            _select_fundamentals_zipper,
            _select_fundamentals_checkpoint,
            _select_metrics,
            _select_stream_checkpoint,
            load_bars_zipper,
            load_fundamentals_zipper,
            load_bars_checkpoint,
            load_fundamentals_checkpoint,
            load_stream_checkpoint,
            load_metrics,
        )
        .build()
    )


def _run_binlog_cdc_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        io_manager = _build_io_manager()
        spec = _build_binlog_cdc_poc(base_dir)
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


def _build_binlog_cdc_payload() -> Dict[str, object]:
    payload = _run_binlog_cdc_etl()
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


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    payload = _build_binlog_cdc_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('zipper_rows:', payload['zipper_rows'])
    print('metrics:', payload['metrics'])
    print('checkpoints:', payload['checkpoints'])
    print('rows_out:', payload['rows_out'])
    return payload


if __name__ == '__main__':
    payload = main()
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])

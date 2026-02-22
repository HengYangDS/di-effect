"""Multi-source fusion -> CDC/PIT zipper PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_data.cdc.checkpoint import build_checkpoint
from di_effect_data.cdc.zipper import merge_cdc_events
from di_effect_data.fusion import build_multi_source_cdc_payload
from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.io_spec.files import file_sink
from di_effect_data.io_spec.files import file_source
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_dataeng.io_connectors.registry import register_dolphindb_io
from di_effect_dataeng.io_connectors.registry import register_file_io
from di_effect_dataeng.io_connectors.registry import register_rdbms_io
from examples.solutions.data_platform._shared._io_utils import write_csv
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

try:
    from faker import Faker  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    Faker = None

Event = Dict[str, object]
Row = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_multi_source_pit_poc(base_dir: Path) -> PipelineSpec:
    """Build the multi-source PIT pipeline spec rooted at the provided base directory."""
    return _build_multi_source_pit_poc(base_dir)


# ============================================================================
# Helpers
# ============================================================================


def _build_faker(seed: int = 42) -> 'Faker':
    """Build faker."""
    fake = Faker()
    fake.seed_instance(seed)
    return fake


def _build_source_rows() -> Tuple[List[Row], List[Row], bool]:
    """Build source rows."""
    fake = _build_faker() if Faker is not None else None
    trade_date = '2026-01-02'
    vendor_a = fake.company() if fake else 'vendor-a'
    vendor_b = fake.company() if fake else 'vendor-b'
    rdbms_rows = [
        {
            'bar_id': f'{trade_date}|600000.SH',
            'symbol': '600000.SH',
            'trade_date': trade_date,
            'open': 10.0,
            'close': 10.2,
            'volume': 1_200_000,
            'updated_at': 100,
            'source': 'rdbms',
            'vendor': vendor_a,
        },
        {
            'bar_id': f'{trade_date}|000001.SZ',
            'symbol': '000001.SZ',
            'trade_date': trade_date,
            'open': 13.0,
            'close': 13.4,
            'volume': 900_000,
            'updated_at': 120,
            'source': 'rdbms',
            'vendor': vendor_a,
        },
    ]
    csv_rows = [
        {
            'bar_id': f'{trade_date}|000001.SZ',
            'symbol': '000001.SZ',
            'trade_date': trade_date,
            'open': 13.0,
            'close': 13.6,
            'volume': 910_000,
            'updated_at': 180,
            'source': 'csv',
            'vendor': vendor_b,
        },
        {
            'bar_id': f'{trade_date}|000002.SZ',
            'symbol': '000002.SZ',
            'trade_date': trade_date,
            'open': 8.8,
            'close': 8.9,
            'volume': 500_000,
            'updated_at': 140,
            'source': 'csv',
            'vendor': vendor_b,
        },
    ]
    return rdbms_rows, csv_rows, fake is not None


def _bootstrap_sqlite(db_path: str, rows: Iterable[Row]) -> None:
    """Bootstrap SQLite."""
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('DROP TABLE IF EXISTS daily_bars')
        cursor.execute(
            'CREATE TABLE daily_bars '
            '(bar_id TEXT, symbol TEXT, trade_date TEXT, open REAL, close REAL, volume INTEGER, '
            'updated_at INTEGER, source TEXT, vendor TEXT)'
        )
        cursor.executemany(
            'INSERT INTO daily_bars '
            '(bar_id, symbol, trade_date, open, close, volume, updated_at, source, vendor) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
            [
                (
                    str(row['bar_id']),
                    str(row['symbol']),
                    str(row['trade_date']),
                    float(row['open']),
                    float(row['close']),
                    int(row['volume']),
                    int(row['updated_at']),
                    str(row['source']),
                    str(row['vendor']),
                )
                for row in rows
            ],
        )
        conn.commit()


def _build_io_manager() -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_rdbms_io(manager)
    register_file_io(manager)
    register_dolphindb_io(manager)
    return manager


@step(name='normalize_events', inputs=('bars_rdbms', 'bars_csv'), outputs=('cdc_payload',))
def _normalize_events(rdbms_rows: List[Row], csv_rows: List[Row]) -> Dict[str, object]:
    return build_multi_source_cdc_payload(
        rdbms_rows,
        csv_rows,
        key_field='bar_id',
        ts_field='updated_at',
        source_field='source',
        after_fields=(
            'bar_id',
            'symbol',
            'trade_date',
            'open',
            'close',
            'volume',
            'vendor',
        ),
    )


@step(name='select_events', inputs=('cdc_payload',), outputs=('bars_cdc',))
def _select_events(payload: Mapping[str, object]) -> List[Event]:
    return list(payload.get('events') or [])


@step(name='select_metrics', inputs=('cdc_payload',), outputs=('cdc_metrics',))
def _select_metrics(payload: Mapping[str, object]) -> Dict[str, object]:
    return dict(payload.get('metrics') or {})


@step(name='merge_zipper', inputs=('bars_cdc',), outputs=('merge_output',))
def _merge_zipper(events: List[Event]) -> Dict[str, object]:
    return {
        'zipper': merge_cdc_events(events),
        'checkpoint': build_checkpoint(events, table='a_share_daily_bars'),
    }


@step(name='select_zipper', inputs=('merge_output',), outputs=('bars_zipper',))
def _select_zipper(payload: Mapping[str, object]) -> List[Row]:
    return list(payload.get('zipper') or [])


@step(name='select_checkpoint', inputs=('merge_output',), outputs=('cdc_checkpoint',))
def _select_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    return dict(payload.get('checkpoint') or {})


def _build_multi_source_pit_poc(base_dir: Path) -> PipelineSpec:
    run_context = build_run_context(
        trade_date='2026-01-02',
        run_id='run_2026-01-02_multi_source',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    sql_path = base_dir / 'a_share_daily_bars.sql'
    sql_path.write_text('SELECT * FROM daily_bars', encoding='utf-8')
    source_rdbms = rdbms_source(
        table='daily_bars',
        database=str(base_dir / 'a_share_daily_bars.db'),
    )
    source_csv = file_source(
        path=str(base_dir / 'a_share_daily_bars.csv'),
        fmt='csv',
        params={'infer_types': True},
    )
    sink_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_daily_bars_zipper',
        path=str(base_dir / 'a_share_daily_bars_zipper.json'),
    )
    sink_checkpoint = file_sink(path=str(base_dir / 'cdc_checkpoint.json'), fmt='json')
    sink_metrics = file_sink(path=str(base_dir / 'cdc_metrics.json'), fmt='json')

    extract_rdbms = extract_step(
        name='extract_rdbms',
        source=source_rdbms,
        outputs=('bars_rdbms',),
        metadata={'sql.path': str(sql_path), 'sql.dialect': 'mysql'},
    )
    extract_csv = extract_step(
        name='extract_csv',
        source=source_csv,
        outputs=('bars_csv',),
    )
    load_zipper = load_step(
        name='load_zipper',
        inputs=('bars_zipper',),
        sink=sink_zipper,
    )
    load_checkpoint = load_step(
        name='load_checkpoint',
        inputs=('cdc_checkpoint',),
        sink=sink_checkpoint,
    )
    load_metrics = load_step(
        name='load_metrics',
        inputs=('cdc_metrics',),
        sink=sink_metrics,
    )

    return (
        pipeline(
            'a_share_daily_multi_source_pit',
            metadata={
                'backfill.window': '2026-01-01/2026-01-02',
                'partition.granularity': 'day',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(
            extract_rdbms,
            extract_csv,
            _normalize_events,
            _select_events,
            _select_metrics,
            _merge_zipper,
            _select_zipper,
            _select_checkpoint,
            load_zipper,
            load_checkpoint,
            load_metrics,
        )
        .build()
    )


def _run_multi_source_pit_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        rdbms_rows, csv_rows, faker_used = _build_source_rows()
        _bootstrap_sqlite(str(base_dir / 'a_share_daily_bars.db'), rdbms_rows)
        write_csv(base_dir / 'a_share_daily_bars.csv', csv_rows)

        io_manager = _build_io_manager()
        spec = _build_multi_source_pit_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        zipper_rows = result.datasets.get('bars_zipper') or []
        metrics = result.datasets.get('cdc_metrics') or {}
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': {'rdbms': len(rdbms_rows), 'csv': len(csv_rows)},
            'cdc_events': len(result.datasets.get('bars_cdc') or []),
            'zipper_rows': len(zipper_rows),
            'metrics': metrics,
            'rows_out': {
                'load_zipper': result.results.get('load_zipper'),
                'load_checkpoint': result.results.get('load_checkpoint'),
                'load_metrics': result.results.get('load_metrics'),
            },
            'sinks_written': {
                'dolphindb': (base_dir / 'a_share_daily_bars_zipper.json').exists(),
                'checkpoint': (base_dir / 'cdc_checkpoint.json').exists(),
                'metrics': (base_dir / 'cdc_metrics.json').exists(),
            },
            'faker_used': faker_used,
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_multi_source_pit_payload() -> Dict[str, object]:
    payload = _run_multi_source_pit_etl()
    payload['steps'] = (
        'extract_rdbms',
        'extract_csv',
        'normalize_events',
        'select_events',
        'select_metrics',
        'merge_zipper',
        'select_zipper',
        'select_checkpoint',
        'load_zipper',
        'load_checkpoint',
        'load_metrics',
    )
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_multi_source_pit_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('cdc_events:', payload['cdc_events'])
    print('zipper_rows:', payload['zipper_rows'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print('faker_used:', payload['faker_used'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()

"""RDBMS CDC -> PIT (zipper) PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

import json
import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping

from di_effect_data.cdc.checkpoint import build_checkpoint
from di_effect_data.cdc.zipper import merge_cdc_events
from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.io_spec.files import file_sink
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_dataeng.io_connectors.registry import register_dolphindb_io
from di_effect_dataeng.io_connectors.registry import register_file_io
from examples.solutions.data_platform._shared._io_utils import require
from examples.solutions.data_platform._shared._io_utils import resolve_db_path
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

Event = Dict[str, object]
Row = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_cdc_pit_poc(base_dir: Path) -> PipelineSpec:
    """Build the CDC PIT pipeline spec rooted at the provided base directory."""
    return _build_cdc_pit_poc(base_dir)


# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_sqlite(db_path: str) -> None:
    """Bootstrap SQLite."""
    events = [
        {
            'pk': '2026-01-02|600000.SH',
            'op': 'c',
            'source_ts': '2026-01-02T09:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-02T09:00:01',
            'after': {
                'bar_id': '2026-01-02|600000.SH',
                'symbol': '600000.SH',
                'trade_date': '2026-01-02',
                'close': 10.0,
                'volume': 1_000_000,
            },
        },
        {
            'pk': '2026-01-02|600000.SH',
            'op': 'u',
            'source_ts': '2026-01-02T09:05:00',
            'source_seq': 2,
            'ingest_ts': '2026-01-02T09:05:01',
            'after': {
                'bar_id': '2026-01-02|600000.SH',
                'symbol': '600000.SH',
                'trade_date': '2026-01-02',
                'close': 10.2,
                'volume': 1_050_000,
            },
        },
        {
            'pk': '2026-01-02|000001.SZ',
            'op': 'c',
            'source_ts': '2026-01-02T10:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-02T10:00:01',
            'after': {
                'bar_id': '2026-01-02|000001.SZ',
                'symbol': '000001.SZ',
                'trade_date': '2026-01-02',
                'close': 13.5,
                'volume': 900_000,
            },
        },
        {
            'pk': '2026-01-02|000001.SZ',
            'op': 'd',
            'source_ts': '2026-01-02T10:10:00',
            'source_seq': 2,
            'ingest_ts': '2026-01-02T10:10:01',
            'after': None,
        },
    ]
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('DROP TABLE IF EXISTS cdc_events')
        cursor.execute(
            'CREATE TABLE cdc_events ('
            'pk TEXT, op TEXT, source_ts TEXT, source_seq INTEGER, ingest_ts TEXT, after_payload TEXT)'
        )
        cursor.executemany(
            'INSERT INTO cdc_events (pk, op, source_ts, source_seq, ingest_ts, after_payload) '
            'VALUES (?, ?, ?, ?, ?, ?)',
            [
                (
                    event['pk'],
                    event['op'],
                    event['source_ts'],
                    event['source_seq'],
                    event['ingest_ts'],
                    json.dumps(event['after']) if event['after'] is not None else None,
                )
                for event in events
            ],
        )
        conn.commit()


def _read_rdbms_cdc(meta: Mapping[str, object]) -> List[Event]:
    """Read rdbms cdc."""
    db_path = resolve_db_path(meta, 'source')
    table = str(require(meta, 'source.table'))
    sql_text = f'SELECT * FROM "{table}"'
    events: List[Event] = []
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(sql_text)
        rows = cursor.fetchall()
    for row in rows:
        payload = row['after_payload']
        after = json.loads(payload) if payload else None
        events.append(
            {
                'pk': row['pk'],
                'op': row['op'],
                'source_ts': row['source_ts'],
                'source_seq': row['source_seq'],
                'ingest_ts': row['ingest_ts'],
                'after': after,
            }
        )
    return events


def _build_io_manager() -> IOManager:
    """Build io manager."""
    manager = IOManager()
    manager.register_source('rdbms', _read_rdbms_cdc)
    register_dolphindb_io(manager)
    register_file_io(manager)
    return manager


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


def _build_cdc_pit_poc(base_dir: Path) -> PipelineSpec:
    run_context = build_run_context(
        trade_date='2026-01-02',
        run_id='run_2026-01-02_cdc',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    sql_path = base_dir / 'cdc_events.sql'
    sql_path.write_text('SELECT * FROM cdc_events', encoding='utf-8')
    source = rdbms_source(
        table='cdc_events',
        database=str(base_dir / 'a_share_cdc.db'),
    )
    sink_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_daily_bars_zipper',
        path=str(base_dir / 'a_share_daily_bars_zipper.json'),
    )
    sink_checkpoint = file_sink(path=str(base_dir / 'cdc_checkpoint.json'), fmt='json')

    extract = extract_step(
        name='extract_cdc',
        source=source,
        outputs=('bars_cdc',),
        metadata={
            'sql.path': str(sql_path),
            'sql.dialect': 'mysql',
            'checkpoint.key': 'a_share_daily_bars:cdc',
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(base_dir / 'cdc_checkpoint.json'),
        },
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

    return (
        pipeline(
            'a_share_daily_cdc_pit',
            metadata={
                'backfill.window': '2026-01-01/2026-01-02',
                'partition.granularity': 'day',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(
            extract,
            _merge_zipper,
            _select_zipper,
            _select_checkpoint,
            load_zipper,
            load_checkpoint,
        )
        .build()
    )


def _run_cdc_pit_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / 'a_share_cdc.db'
        _bootstrap_sqlite(str(db_path))
        io_manager = _build_io_manager()
        spec = _build_cdc_pit_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        zipper_path = base_dir / 'a_share_daily_bars_zipper.json'
        checkpoint_path = base_dir / 'cdc_checkpoint.json'
        zipper_rows = result.datasets.get('bars_zipper') or []
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(result.datasets.get('bars_cdc') or []),
            'zipper_rows': len(zipper_rows),
            'rows_out': {
                'load_zipper': result.results.get('load_zipper'),
                'load_checkpoint': result.results.get('load_checkpoint'),
            },
            'sinks_written': {
                'dolphindb': zipper_path.exists(),
                'checkpoint': checkpoint_path.exists(),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_cdc_pit_payload() -> Dict[str, object]:
    payload = _run_cdc_pit_etl()
    payload['steps'] = (
        'extract_cdc',
        '_merge_zipper',
        '_select_zipper',
        '_select_checkpoint',
        'load_zipper',
        'load_checkpoint',
    )
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_cdc_pit_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('zipper_rows:', payload['zipper_rows'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()

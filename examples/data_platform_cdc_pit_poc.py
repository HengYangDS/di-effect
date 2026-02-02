"""RDBMS CDC -> PIT (zipper) PoC for the data platform DSL."""

import json
import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping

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

Event = Dict[str, object]
Row = Dict[str, object]


def _require(meta: Mapping[str, object], key: str) -> object:
    value = meta.get(key)
    if value in (None, ''):
        raise ValueError(f'{key} is required')
    return value


def _resolve_db_path(meta: Mapping[str, object], prefix: str) -> str:
    database = meta.get(f'{prefix}.database')
    if database is None:
        params = meta.get(f'{prefix}.params')
        if isinstance(params, Mapping):
            database = params.get('database')
    if database is None:
        raise ValueError(f'{prefix}.database is required')
    return str(database)


def _bootstrap_sqlite(db_path: str) -> None:
    events = [
        {
            'pk': '1',
            'op': 'c',
            'source_ts': '2026-01-01T09:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-01T09:00:01',
            'after': {'order_id': 1, 'amount': 10.0, 'status': 'new'},
        },
        {
            'pk': '1',
            'op': 'u',
            'source_ts': '2026-01-01T09:05:00',
            'source_seq': 2,
            'ingest_ts': '2026-01-01T09:05:01',
            'after': {'order_id': 1, 'amount': 10.0, 'status': 'filled'},
        },
        {
            'pk': '2',
            'op': 'c',
            'source_ts': '2026-01-01T10:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-01T10:00:01',
            'after': {'order_id': 2, 'amount': 15.5, 'status': 'pending'},
        },
        {
            'pk': '2',
            'op': 'd',
            'source_ts': '2026-01-01T10:10:00',
            'source_seq': 2,
            'ingest_ts': '2026-01-01T10:10:01',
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
    db_path = _resolve_db_path(meta, 'source')
    table = str(_require(meta, 'source.table'))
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


def _write_dolphindb(meta: Mapping[str, object], rows: List[Row]) -> int:
    path = Path(str(_require(meta, 'sink.path')))
    payload = {
        'database': meta.get('sink.database'),
        'table': meta.get('sink.table'),
        'rows': rows,
    }
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
    return len(rows)


def _write_file(meta: Mapping[str, object], payload: object) -> int:
    path = Path(str(_require(meta, 'sink.path')))
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
    return 1


def _build_io_manager() -> IOManager:
    manager = IOManager()
    manager.register_source('rdbms', _read_rdbms_cdc)
    manager.register_sink('dolphindb', _write_dolphindb)
    manager.register_sink('file', _write_file)
    return manager


@step(name='merge_zipper', inputs=('orders_cdc',), outputs=('merge_output',))
def merge_zipper(events: List[Event]) -> Dict[str, object]:
    return {
        'zipper': merge_cdc_events(events),
        'checkpoint': build_checkpoint(events, table='orders'),
    }


@step(name='select_zipper', inputs=('merge_output',), outputs=('orders_zipper',))
def select_zipper(payload: Mapping[str, object]) -> List[Row]:
    return list(payload.get('zipper') or [])


@step(name='select_checkpoint', inputs=('merge_output',), outputs=('cdc_checkpoint',))
def select_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    return dict(payload.get('checkpoint') or {})


def build_cdc_pit_poc(base_dir: Path) -> PipelineSpec:
    sql_path = base_dir / 'cdc_events.sql'
    sql_path.write_text('SELECT * FROM cdc_events', encoding='utf-8')
    source = {
        'type': 'rdbms',
        'table': 'cdc_events',
        'params': {'database': str(base_dir / 'cdc.db')},
    }
    sink_zipper = {
        'type': 'dolphindb',
        'database': 'dfs://ods',
        'table': 'orders_zipper',
        'path': str(base_dir / 'orders_zipper.json'),
    }
    sink_checkpoint = {
        'type': 'file',
        'path': str(base_dir / 'cdc_checkpoint.json'),
        'format': 'json',
    }

    extract = extract_step(
        name='extract_cdc',
        source=source,
        outputs=('orders_cdc',),
        metadata={
            'sql.path': str(sql_path),
            'sql.dialect': 'mysql',
            'checkpoint.key': 'orders:cdc',
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(base_dir / 'cdc_checkpoint.json'),
        },
    )
    load_zipper = load_step(
        name='load_zipper',
        inputs=('orders_zipper',),
        sink=sink_zipper,
    )
    load_checkpoint = load_step(
        name='load_checkpoint',
        inputs=('cdc_checkpoint',),
        sink=sink_checkpoint,
    )

    return (
        pipeline(
            'orders_cdc_pit',
            metadata={
                'backfill.window': '2026-01-01/2026-01-02',
                'partition.granularity': 'day',
            },
        )
        .steps(
            extract,
            merge_zipper,
            select_zipper,
            select_checkpoint,
            load_zipper,
            load_checkpoint,
        )
        .edges(
            ('extract_cdc', 'merge_zipper'),
            ('merge_zipper', 'select_zipper'),
            ('merge_zipper', 'select_checkpoint'),
            ('select_zipper', 'load_zipper'),
            ('select_checkpoint', 'load_checkpoint'),
        )
        .build()
    )


def run_cdc_pit_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / 'cdc.db'
        _bootstrap_sqlite(str(db_path))
        io_manager = _build_io_manager()
        spec = build_cdc_pit_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        zipper_path = base_dir / 'orders_zipper.json'
        checkpoint_path = base_dir / 'cdc_checkpoint.json'
        zipper_rows = result.datasets.get('orders_zipper') or []
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(result.datasets.get('orders_cdc') or []),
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


def build_cdc_pit_payload() -> Dict[str, object]:
    payload = run_cdc_pit_etl()
    payload['steps'] = (
        'extract_cdc',
        'merge_zipper',
        'select_zipper',
        'select_checkpoint',
        'load_zipper',
        'load_checkpoint',
    )
    return payload


if __name__ == '__main__':
    payload = build_cdc_pit_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('zipper_rows:', payload['zipper_rows'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])

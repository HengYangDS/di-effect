"""Multi-source fusion -> CDC/PIT zipper PoC for the data platform DSL."""

import csv
import json
import shutil
import sqlite3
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

try:
    from faker import Faker  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    Faker = None

Event = Dict[str, object]
Row = Dict[str, object]
BASE_TS = datetime(2026, 1, 1, 0, 0, 0)


def _write_csv(path: Path, rows: Iterable[Row]) -> None:
    rows = list(rows)
    if not rows:
        path.write_text('', encoding='utf-8')
        return
    fieldnames = list(rows[0].keys())
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _require(meta: Mapping[str, object], key: str) -> object:
    value = meta.get(key)
    if value in (None, ''):
        raise ValueError(f'{key} is required')
    return value


def _resolve_db_path(meta: Mapping[str, object]) -> str:
    database = meta.get('source.database')
    if database is None:
        params = meta.get('source.params')
        if isinstance(params, Mapping):
            database = params.get('database')
    if database is None:
        raise ValueError('source.database is required')
    return str(database)


def _build_faker(seed: int = 42) -> 'Faker':
    fake = Faker()
    fake.seed_instance(seed)
    return fake


def _build_source_rows() -> Tuple[List[Row], List[Row], bool]:
    fake = _build_faker() if Faker is not None else None
    rdbms_rows = [
        {
            'order_id': 1,
            'amount': 10.0,
            'updated_at': 100,
            'status': 'new',
            'customer': fake.name() if fake else 'customer-1',
            'source': 'rdbms',
        },
        {
            'order_id': 2,
            'amount': 15.5,
            'updated_at': 120,
            'status': 'pending',
            'customer': fake.name() if fake else 'customer-2',
            'source': 'rdbms',
        },
    ]
    csv_rows = [
        {
            'order_id': 2,
            'amount': 16.0,
            'updated_at': 180,
            'status': 'filled',
            'customer': fake.name() if fake else 'customer-2b',
            'source': 'csv',
        },
        {
            'order_id': 3,
            'amount': 7.25,
            'updated_at': 140,
            'status': 'filled',
            'customer': fake.name() if fake else 'customer-3',
            'source': 'csv',
        },
    ]
    return rdbms_rows, csv_rows, fake is not None


def _bootstrap_sqlite(db_path: str, rows: Iterable[Row]) -> None:
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('DROP TABLE IF EXISTS orders')
        cursor.execute(
            'CREATE TABLE orders (order_id INTEGER, amount REAL, updated_at INTEGER, status TEXT, customer TEXT, source TEXT)'
        )
        cursor.executemany(
            'INSERT INTO orders (order_id, amount, updated_at, status, customer, source) VALUES (?, ?, ?, ?, ?, ?)',
            [
                (
                    int(row['order_id']),
                    float(row['amount']),
                    int(row['updated_at']),
                    str(row['status']),
                    str(row['customer']),
                    str(row['source']),
                )
                for row in rows
            ],
        )
        conn.commit()


def _read_rdbms(meta: Mapping[str, object]) -> List[Row]:
    db_path = _resolve_db_path(meta)
    sql_path = meta.get('sql.path')
    if sql_path:
        sql_text = Path(str(sql_path)).read_text(encoding='utf-8').strip()
    else:
        table = str(_require(meta, 'source.table'))
        sql_text = f'SELECT * FROM "{table}"'
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(sql_text)
        rows = cursor.fetchall()
    return [dict(row) for row in rows]


def _read_csv(meta: Mapping[str, object]) -> List[Row]:
    path = Path(str(_require(meta, 'source.path')))
    fmt = meta.get('source.format', 'csv')
    if fmt != 'csv':
        raise ValueError('PoC only supports source.format=csv')
    with path.open('r', encoding='utf-8', newline='') as handle:
        reader = csv.DictReader(handle)
        rows = []
        for row in reader:
            rows.append(
                {
                    'order_id': int(row['order_id']),
                    'amount': float(row['amount']),
                    'updated_at': int(row['updated_at']),
                    'status': row['status'],
                    'customer': row['customer'],
                    'source': row['source'],
                }
            )
    return rows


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
    manager.register_source('rdbms', _read_rdbms)
    manager.register_source('file', _read_csv)
    manager.register_sink('dolphindb', _write_dolphindb)
    manager.register_sink('file', _write_file)
    return manager


def _to_ts(value: int) -> str:
    return (BASE_TS + timedelta(seconds=value)).strftime('%Y-%m-%dT%H:%M:%S')


@step(name='normalize_events', inputs=('orders_rdbms', 'orders_csv'), outputs=('cdc_payload',))
def normalize_events(rdbms_rows: List[Row], csv_rows: List[Row]) -> Dict[str, object]:
    events: List[Event] = []
    seq_by_pk: Dict[str, int] = {}
    sources_by_pk: Dict[str, set] = {}
    latest_source: Dict[str, str] = {}

    for row in sorted(list(rdbms_rows) + list(csv_rows), key=lambda item: int(item['updated_at'])):
        pk = str(row['order_id'])
        sources_by_pk.setdefault(pk, set()).add(str(row['source']))
        seq_by_pk[pk] = seq_by_pk.get(pk, 0) + 1
        latest_source[pk] = str(row['source'])
        events.append(
            {
                'pk': pk,
                'op': 'c' if row['source'] == 'rdbms' and seq_by_pk[pk] == 1 else 'u',
                'source_ts': _to_ts(int(row['updated_at'])),
                'source_seq': seq_by_pk[pk],
                'ingest_ts': _to_ts(int(row['updated_at']) + 1),
                'after': {
                    'order_id': row['order_id'],
                    'amount': row['amount'],
                    'status': row['status'],
                    'customer': row['customer'],
                },
            }
        )

    overlap_keys = sum(1 for sources in sources_by_pk.values() if len(sources) > 1)
    latest_source_counts = {'rdbms': 0, 'csv': 0}
    for source in latest_source.values():
        if source in latest_source_counts:
            latest_source_counts[source] += 1
    metrics = {
        'input_counts': {'rdbms': len(rdbms_rows), 'csv': len(csv_rows)},
        'unique_keys': len(sources_by_pk),
        'overlap_keys': overlap_keys,
        'events_total': len(events),
        'latest_source': latest_source_counts,
    }
    return {'events': events, 'metrics': metrics}


@step(name='select_events', inputs=('cdc_payload',), outputs=('orders_cdc',))
def select_events(payload: Mapping[str, object]) -> List[Event]:
    return list(payload.get('events') or [])


@step(name='select_metrics', inputs=('cdc_payload',), outputs=('cdc_metrics',))
def select_metrics(payload: Mapping[str, object]) -> Dict[str, object]:
    return dict(payload.get('metrics') or {})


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


def build_multi_source_pit_poc(base_dir: Path) -> PipelineSpec:
    sql_path = base_dir / 'orders.sql'
    sql_path.write_text('SELECT * FROM orders', encoding='utf-8')
    source_rdbms = {
        'type': 'rdbms',
        'table': 'orders',
        'params': {'database': str(base_dir / 'orders.db')},
    }
    source_csv = {
        'type': 'file',
        'path': str(base_dir / 'orders.csv'),
        'format': 'csv',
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
    sink_metrics = {
        'type': 'file',
        'path': str(base_dir / 'cdc_metrics.json'),
        'format': 'json',
    }

    extract_rdbms = extract_step(
        name='extract_rdbms',
        source=source_rdbms,
        outputs=('orders_rdbms',),
        metadata={'sql.path': str(sql_path), 'sql.dialect': 'mysql'},
    )
    extract_csv = extract_step(
        name='extract_csv',
        source=source_csv,
        outputs=('orders_csv',),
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
    load_metrics = load_step(
        name='load_metrics',
        inputs=('cdc_metrics',),
        sink=sink_metrics,
    )

    return (
        pipeline(
            'orders_multi_source_pit',
            metadata={
                'backfill.window': '2026-01-01/2026-01-02',
                'partition.granularity': 'day',
            },
        )
        .steps(
            extract_rdbms,
            extract_csv,
            normalize_events,
            select_events,
            select_metrics,
            merge_zipper,
            select_zipper,
            select_checkpoint,
            load_zipper,
            load_checkpoint,
            load_metrics,
        )
        .edges(
            ('extract_rdbms', 'normalize_events'),
            ('extract_csv', 'normalize_events'),
            ('normalize_events', 'select_events'),
            ('normalize_events', 'select_metrics'),
            ('select_events', 'merge_zipper'),
            ('merge_zipper', 'select_zipper'),
            ('merge_zipper', 'select_checkpoint'),
            ('select_zipper', 'load_zipper'),
            ('select_checkpoint', 'load_checkpoint'),
            ('select_metrics', 'load_metrics'),
        )
        .build()
    )


def run_multi_source_pit_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        rdbms_rows, csv_rows, faker_used = _build_source_rows()
        _bootstrap_sqlite(str(base_dir / 'orders.db'), rdbms_rows)
        _write_csv(base_dir / 'orders.csv', csv_rows)

        io_manager = _build_io_manager()
        spec = build_multi_source_pit_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        zipper_rows = result.datasets.get('orders_zipper') or []
        metrics = result.datasets.get('cdc_metrics') or {}
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': {'rdbms': len(rdbms_rows), 'csv': len(csv_rows)},
            'cdc_events': len(result.datasets.get('orders_cdc') or []),
            'zipper_rows': len(zipper_rows),
            'metrics': metrics,
            'rows_out': {
                'load_zipper': result.results.get('load_zipper'),
                'load_checkpoint': result.results.get('load_checkpoint'),
                'load_metrics': result.results.get('load_metrics'),
            },
            'sinks_written': {
                'dolphindb': (base_dir / 'orders_zipper.json').exists(),
                'checkpoint': (base_dir / 'cdc_checkpoint.json').exists(),
                'metrics': (base_dir / 'cdc_metrics.json').exists(),
            },
            'faker_used': faker_used,
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def build_multi_source_pit_payload() -> Dict[str, object]:
    payload = run_multi_source_pit_etl()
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


if __name__ == '__main__':
    payload = build_multi_source_pit_payload()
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

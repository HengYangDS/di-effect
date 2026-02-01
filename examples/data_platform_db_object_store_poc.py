"""DB + object store ETL PoC for the data platform DSL."""

import csv
import json
import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Dict
from typing import Iterable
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

Row = Dict[str, object]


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


def _read_csv(path: Path) -> List[Row]:
    with path.open('r', encoding='utf-8', newline='') as handle:
        reader = csv.DictReader(handle)
        return [
            {
                'order_id': int(row['order_id']),
                'amount': float(row['amount']),
            }
            for row in reader
        ]


def _write_json(path: Path, rows: Iterable[Row]) -> None:
    payload = list(rows)
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')


def _read_json(path: Path) -> List[Row]:
    payload = json.loads(path.read_text(encoding='utf-8'))
    return list(payload)


def _require(meta: Mapping[str, object], key: str) -> object:
    value = meta.get(key)
    if value in (None, ''):
        raise ValueError(f'{key} is required')
    return value


def _resolve_db_path(meta: Mapping[str, object], prefix: str) -> str:
    database = meta.get(f'{prefix}.database')
    if database is None:
        database = meta.get(f'{prefix}.path')
    if database is None:
        params = meta.get(f'{prefix}.params')
        if isinstance(params, Mapping):
            database = params.get('database') or params.get('path')
    if database is None:
        raise ValueError(f'{prefix}.database or {prefix}.path is required')
    return str(database)


def _sqlite_type(value: object) -> str:
    if isinstance(value, bool):
        return 'INTEGER'
    if isinstance(value, int):
        return 'INTEGER'
    if isinstance(value, float):
        return 'REAL'
    return 'TEXT'


def _read_object_store(meta: Mapping[str, object]) -> List[Row]:
    path = Path(str(_require(meta, 'source.path')))
    fmt = meta.get('source.format', 'csv')
    if fmt == 'csv':
        return _read_csv(path)
    if fmt == 'json':
        return _read_json(path)
    raise ValueError('PoC only supports source.format=csv/json')


def _write_object_store(meta: Mapping[str, object], rows: List[Row]) -> int:
    path = Path(str(_require(meta, 'sink.path')))
    fmt = meta.get('sink.format', 'json')
    if fmt == 'csv':
        _write_csv(path, rows)
        return len(rows)
    if fmt == 'json':
        _write_json(path, rows)
        return len(rows)
    raise ValueError('PoC only supports sink.format=csv/json')


def _read_rdbms(meta: Mapping[str, object]) -> List[Row]:
    table = str(_require(meta, 'source.table'))
    db_path = _resolve_db_path(meta, 'source')
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(f'SELECT * FROM "{table}"')
        rows = cursor.fetchall()
    return [dict(row) for row in rows]


def _write_rdbms(meta: Mapping[str, object], rows: List[Row]) -> int:
    table = str(_require(meta, 'sink.table'))
    db_path = _resolve_db_path(meta, 'sink')
    if not rows:
        return 0
    columns = sorted(rows[0].keys())
    column_defs = ', '.join(
        f'"{column}" {_sqlite_type(rows[0][column])}'
        for column in columns
    )
    insert_cols = ', '.join(f'"{column}"' for column in columns)
    placeholders = ', '.join('?' for _ in columns)
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        mode = meta.get('sink.mode', 'append')
        if mode == 'overwrite':
            cursor.execute(f'DROP TABLE IF EXISTS "{table}"')
        cursor.execute(f'CREATE TABLE IF NOT EXISTS "{table}" ({column_defs})')
        values = [[row.get(column) for column in columns] for row in rows]
        cursor.executemany(
            f'INSERT INTO "{table}" ({insert_cols}) VALUES ({placeholders})',
            values,
        )
        conn.commit()
    return len(rows)


def _build_io_manager() -> IOManager:
    manager = IOManager()
    manager.register_source('s3', _read_object_store)
    manager.register_sink('s3', _write_object_store)
    manager.register_source('rdbms', _read_rdbms)
    manager.register_sink('rdbms', _write_rdbms)
    return manager


@step(inputs=('orders_raw',), outputs=('orders_curated',))
def transform_orders(rows: List[Row]) -> List[Row]:
    return [
        {
            'order_id': row['order_id'],
            'amount': row['amount'],
            'amount_taxed': round(row['amount'] * 1.1, 2),
        }
        for row in rows
    ]


@step(name='prepare_export', inputs=('orders_curated',), outputs=('orders_export',))
def prepare_export(rows: List[Row]) -> List[Row]:
    return [
        {
            'order_id': row['order_id'],
            'amount': row['amount'],
            'amount_taxed': row['amount_taxed'],
        }
        for row in rows
    ]


def build_object_store_to_db_poc(base_dir: Path) -> PipelineSpec:
    source = {
        'type': 's3',
        'uri': 's3://demo-bucket/orders_raw.csv',
        'path': str(base_dir / 'orders_raw.csv'),
        'format': 'csv',
    }
    sink = {
        'type': 'rdbms',
        'database': str(base_dir / 'warehouse.db'),
        'table': 'orders_curated',
        'mode': 'overwrite',
    }

    extract = extract_step(
        name='extract_orders',
        source=source,
        outputs=('orders_raw',),
    )
    load_db = load_step(
        name='load_db',
        inputs=('orders_curated',),
        sink=sink,
    )

    return (
        pipeline('orders_object_store_to_db')
        .steps(extract, transform_orders, load_db)
        .build()
    )


def build_db_to_object_store_poc(base_dir: Path) -> PipelineSpec:
    source = {
        'type': 'rdbms',
        'table': 'orders_curated',
        'path': str(base_dir / 'warehouse.db'),
    }
    sink = {
        'type': 's3',
        'uri': 's3://demo-bucket/orders_curated.json',
        'path': str(base_dir / 'orders_curated.json'),
        'format': 'json',
    }

    extract = extract_step(
        name='extract_db',
        source=source,
        outputs=('orders_curated',),
    )
    load_object = load_step(
        name='load_object',
        inputs=('orders_export',),
        sink=sink,
    )

    return (
        pipeline('orders_db_to_object_store')
        .steps(extract, prepare_export, load_object)
        .build()
    )


def run_db_object_store_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        _write_csv(
            base_dir / 'orders_raw.csv',
            [
                {'order_id': 1, 'amount': 10.0},
                {'order_id': 2, 'amount': 15.5},
            ],
        )
        io_manager = _build_io_manager()

        load_spec = build_object_store_to_db_poc(base_dir)
        load_result = run_pipeline_with_io(load_spec, io_manager)

        export_spec = build_db_to_object_store_poc(base_dir)
        export_result = run_pipeline_with_io(export_spec, io_manager)

        export_path = base_dir / 'orders_curated.json'
        return {
            'object_to_db': {
                'name': load_spec.name,
                'rows_in': len(load_result.datasets['orders_raw']),
                'rows_out': load_result.results.get('load_db'),
                'db_written': (base_dir / 'warehouse.db').exists(),
                'mermaid': export_mermaid(load_spec),
            },
            'db_to_object': {
                'name': export_spec.name,
                'rows_in': len(export_result.datasets['orders_curated']),
                'rows_out': export_result.results.get('load_object'),
                'object_written': export_path.exists(),
                'mermaid': export_mermaid(export_spec),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def build_db_object_store_payload() -> Dict[str, object]:
    payload = run_db_object_store_etl()
    payload['object_to_db']['steps'] = (
        'extract_orders',
        'transform_orders',
        'load_db',
    )
    payload['db_to_object']['steps'] = (
        'extract_db',
        'prepare_export',
        'load_object',
    )
    return payload


if __name__ == '__main__':
    payload = build_db_object_store_payload()
    print('object_to_db:', payload['object_to_db'])
    print('db_to_object:', payload['db_to_object'])

"""Multi-source fusion PoC: RDBMS + CSV -> DolphinDB + CSV."""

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
from typing import Optional
from typing import Tuple

from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.pipeline import PipelineSpec
from di_effect_data.pipeline import export_mermaid
from di_effect_data.pipeline import extract_step
from di_effect_data.pipeline import load_step
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step

try:
    from faker import Faker  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    Faker = None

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


def _build_faker(seed: int = 42) -> Optional['Faker']:
    if Faker is None:
        return None
    fake = Faker()
    fake.seed_instance(seed)
    return fake


def _build_source_rows() -> Tuple[List[Row], List[Row], bool]:
    fake = _build_faker()
    rdbms_rows = [
        {
            'order_id': 1,
            'amount': 10.0,
            'updated_at': 100,
            'status': 'filled',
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


def _write_file(meta: Mapping[str, object], rows: List[Row]) -> int:
    path = Path(str(_require(meta, 'sink.path')))
    fmt = meta.get('sink.format', 'csv')
    if fmt != 'csv':
        raise ValueError('PoC only supports sink.format=csv')
    _write_csv(path, rows)
    return len(rows)


def _build_io_manager() -> IOManager:
    manager = IOManager()
    manager.register_source('rdbms', _read_rdbms)
    manager.register_source('file', _read_csv)
    manager.register_sink('dolphindb', _write_dolphindb)
    manager.register_sink('file', _write_file)
    return manager


@step(inputs=('orders_rdbms', 'orders_csv'), outputs=('orders_fused',))
def merge_sources(rdbms_rows: List[Row], csv_rows: List[Row]) -> List[Row]:
    merged: Dict[int, Row] = {}
    for row in list(rdbms_rows) + list(csv_rows):
        order_id = int(row['order_id'])
        updated_at = int(row['updated_at'])
        existing = merged.get(order_id)
        if existing is None or updated_at >= int(existing['updated_at']):
            merged[order_id] = row
    return list(merged.values())


def build_multi_source_poc(base_dir: Path, db_path: Path, csv_path: Path) -> PipelineSpec:
    sql_path = base_dir / 'orders.sql'
    sql_path.write_text('SELECT * FROM orders', encoding='utf-8')

    extract_rdbms = extract_step(
        name='extract_rdbms',
        source={
            'type': 'rdbms',
            'table': 'orders',
            'params': {'database': str(db_path)},
        },
        outputs=('orders_rdbms',),
        metadata={'sql.path': str(sql_path), 'sql.dialect': 'mysql'},
    )
    extract_csv = extract_step(
        name='extract_csv',
        source={
            'type': 'file',
            'path': str(csv_path),
            'format': 'csv',
        },
        outputs=('orders_csv',),
    )
    load_ddb = load_step(
        name='load_ddb',
        inputs=('orders_fused',),
        sink={
            'type': 'dolphindb',
            'database': 'dfs://warehouse',
            'table': 'orders_fused',
            'path': str(base_dir / 'orders_fused_ddb.json'),
        },
    )
    load_csv = load_step(
        name='load_csv',
        inputs=('orders_fused',),
        sink={
            'type': 'file',
            'path': str(base_dir / 'orders_fused.csv'),
            'format': 'csv',
        },
    )

    builder = pipeline('orders_multi_source_fusion').steps(
        extract_rdbms,
        extract_csv,
        merge_sources,
        load_ddb,
        load_csv,
    )
    builder.edges(
        ('extract_rdbms', 'merge_sources'),
        ('extract_csv', 'merge_sources'),
        ('merge_sources', 'load_ddb'),
        ('merge_sources', 'load_csv'),
    )
    return builder.build()


def run_multi_source_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / 'orders.db'
        csv_path = base_dir / 'orders_csv.csv'
        rdbms_rows, csv_rows, faker_used = _build_source_rows()
        _bootstrap_sqlite(str(db_path), rdbms_rows)
        _write_csv(csv_path, csv_rows)

        spec = build_multi_source_poc(base_dir, db_path, csv_path)
        io_manager = _build_io_manager()
        result = run_pipeline_with_io(spec, io_manager)

        ddb_path = base_dir / 'orders_fused_ddb.json'
        out_csv = base_dir / 'orders_fused.csv'
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': {
                'rdbms': len(result.datasets['orders_rdbms']),
                'csv': len(result.datasets['orders_csv']),
            },
            'rows_fused': len(result.datasets['orders_fused']),
            'rows_out': {
                'load_ddb': result.results.get('load_ddb'),
                'load_csv': result.results.get('load_csv'),
            },
            'sinks_written': {
                'dolphindb': ddb_path.exists(),
                'csv': out_csv.exists(),
            },
            'faker_used': faker_used,
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def build_multi_source_payload() -> Dict[str, object]:
    payload = run_multi_source_etl()
    payload['steps'] = (
        'extract_rdbms',
        'extract_csv',
        'merge_sources',
        'load_ddb',
        'load_csv',
    )
    return payload


if __name__ == '__main__':
    payload = build_multi_source_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('rows_fused:', payload['rows_fused'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print('faker_used:', payload['faker_used'])
    print(payload['mermaid'])

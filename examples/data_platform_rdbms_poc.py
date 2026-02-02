"""RDBMS (MySQL-style) -> DolphinDB + CSV ETL PoC for the data platform DSL."""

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
from di_effect_data.io_runtime import io_pipeline
from di_effect_data.pipeline import PipelineSpec
from di_effect_data.pipeline import etl_fanout
from di_effect_data.pipeline import export_mermaid
from di_effect_data.pipeline import extract_step
from di_effect_data.pipeline import load_step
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
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('DROP TABLE IF EXISTS orders')
        cursor.execute(
            'CREATE TABLE orders (order_id INTEGER, amount REAL, status TEXT)'
        )
        cursor.executemany(
            'INSERT INTO orders (order_id, amount, status) VALUES (?, ?, ?)',
            [(1, 10.0, 'filled'), (2, 15.5, 'pending')],
        )
        conn.commit()


def _read_rdbms(meta: Mapping[str, object]) -> List[Row]:
    db_path = _resolve_db_path(meta, 'source')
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
    manager.register_sink('dolphindb', _write_dolphindb)
    manager.register_sink('file', _write_file)
    return manager


@step(inputs=('orders_raw',), outputs=('orders_curated',))
def transform_orders(rows: List[Row]) -> List[Row]:
    return [
        {
            'order_id': row['order_id'],
            'amount': row['amount'],
            'amount_taxed': round(float(row['amount']) * 1.1, 2),
            'status': row['status'],
        }
        for row in rows
    ]


def build_rdbms_poc(base_dir: Path) -> PipelineSpec:
    sql_path = base_dir / 'orders.sql'
    sql_path.write_text('SELECT * FROM orders', encoding='utf-8')
    source = {
        'type': 'rdbms',
        'table': 'orders',
        'params': {'database': str(base_dir / 'orders.db')},
    }
    sink_ddb = {
        'type': 'dolphindb',
        'database': 'dfs://warehouse',
        'table': 'orders',
        'path': str(base_dir / 'orders_ddb.json'),
    }
    sink_csv = {
        'type': 'file',
        'path': str(base_dir / 'orders_curated.csv'),
        'format': 'csv',
    }

    extract = extract_step(
        name='extract_rdbms',
        source=source,
        outputs=('orders_raw',),
        metadata={'sql.path': str(sql_path), 'sql.dialect': 'mysql'},
    )
    load_ddb = load_step(
        name='load_ddb',
        inputs=('orders_curated',),
        sink=sink_ddb,
    )
    load_csv = load_step(
        name='load_csv',
        inputs=('orders_curated',),
        sink=sink_csv,
    )

    return etl_fanout(
        'orders_rdbms_to_ddb_csv',
        extract,
        transform_orders,
        load_ddb,
        load_csv,
        upstream='transform_orders',
        downstreams=('load_ddb', 'load_csv'),
    )


def run_rdbms_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / 'orders.db'
        _bootstrap_sqlite(str(db_path))
        io_manager = _build_io_manager()
        spec = build_rdbms_poc(base_dir)
        result = io_pipeline(
            spec.name,
            io_manager,
            *spec.steps,
            fanout_upstream='transform_orders',
            fanout_downstreams=('load_ddb', 'load_csv'),
        )
        ddb_path = base_dir / 'orders_ddb.json'
        csv_path = base_dir / 'orders_curated.csv'
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(result.datasets['orders_raw']),
            'rows_out': {
                'load_ddb': result.results.get('load_ddb'),
                'load_csv': result.results.get('load_csv'),
            },
            'sinks_written': {
                'dolphindb': ddb_path.exists(),
                'csv': csv_path.exists(),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def build_rdbms_payload() -> Dict[str, object]:
    payload = run_rdbms_etl()
    payload['steps'] = (
        'extract_rdbms',
        'transform_orders',
        'load_ddb',
        'load_csv',
    )
    return payload


if __name__ == '__main__':
    payload = build_rdbms_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])

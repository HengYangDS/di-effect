"""RDBMS (MySQL-style) -> DolphinDB + CSV ETL PoC for the data platform DSL."""

import shutil
import tempfile
from pathlib import Path
from typing import Dict
from typing import List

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
from di_effect_dataeng.io_connectors import register_rdbms_io

import sqlite3

Row = Dict[str, object]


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


def _build_io_manager() -> IOManager:
    manager = IOManager()
    register_rdbms_io(manager)
    register_dolphindb_io(manager)
    register_file_io(manager)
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

    builder = pipeline('orders_rdbms_to_ddb_csv').steps(
        extract,
        transform_orders,
        load_ddb,
        load_csv,
    )
    return builder.build()


def run_rdbms_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / 'orders.db'
        _bootstrap_sqlite(str(db_path))
        io_manager = _build_io_manager()
        spec = build_rdbms_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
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

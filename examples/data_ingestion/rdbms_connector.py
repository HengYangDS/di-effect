"""A-share daily bars (RDBMS) -> DolphinDB + CSV ETL PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Dict
from typing import List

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
from di_effect_dataeng.io_connectors.registry import register_rdbms_io
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

Row = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_rdbms_poc(base_dir: Path) -> PipelineSpec:
    """Build the RDBMS connector pipeline spec rooted at the provided base directory."""
    return _build_rdbms_poc(base_dir)


# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_sqlite(db_path: str) -> None:
    """Bootstrap SQLite."""
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('DROP TABLE IF EXISTS daily_prices')
        cursor.execute(
            'CREATE TABLE daily_prices (trade_date TEXT, symbol TEXT, open REAL, close REAL)'
        )
        cursor.executemany(
            'INSERT INTO daily_prices (trade_date, symbol, open, close) VALUES (?, ?, ?, ?)',
            [
                ('2026-01-02', '600000.SH', 10.0, 10.5),
                ('2026-01-02', '000001.SZ', 12.0, 12.6),
            ],
        )
        conn.commit()


def _build_io_manager() -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_rdbms_io(manager)
    register_dolphindb_io(manager)
    register_file_io(manager)
    return manager


@step(name='transform_bars', inputs=('bars_raw',), outputs=('bars_curated',))
def _transform_bars(rows: List[Row]) -> List[Row]:
    return [
        {
            'trade_date': row['trade_date'],
            'symbol': row['symbol'],
            'open': row['open'],
            'close': row['close'],
            'ret': round(float(row['close']) / float(row['open']) - 1.0, 6),
        }
        for row in rows
    ]


def _build_rdbms_poc(base_dir: Path) -> PipelineSpec:
    run_context = build_run_context(trade_date='2026-01-02')
    sql_path = base_dir / 'daily_prices.sql'
    sql_path.write_text('SELECT * FROM daily_prices', encoding='utf-8')
    source = rdbms_source(
        table='daily_prices',
        database=str(base_dir / 'daily_prices.db'),
    )
    sink_ddb = dolphindb_sink(
        database='dfs://warehouse',
        table='a_share_daily',
        path=str(base_dir / 'a_share_daily_ddb.json'),
    )
    sink_csv = file_sink(path=str(base_dir / 'a_share_daily_curated.csv'), fmt='csv')

    extract = extract_step(
        name='extract_rdbms',
        source=source,
        outputs=('bars_raw',),
        metadata={'sql.path': str(sql_path), 'sql.dialect': 'mysql'},
    )
    load_ddb = load_step(
        name='load_ddb',
        inputs=('bars_curated',),
        sink=sink_ddb,
    )
    load_csv = load_step(
        name='load_csv',
        inputs=('bars_curated',),
        sink=sink_csv,
    )

    builder = pipeline(
        'a_share_rdbms_to_ddb_csv',
        run_context=run_context,
        require_run_context=True,
    ).steps(extract, _transform_bars, load_ddb, load_csv)
    return builder.build()


def _run_rdbms_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / 'daily_prices.db'
        _bootstrap_sqlite(str(db_path))
        io_manager = _build_io_manager()
        spec = _build_rdbms_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        ddb_path = base_dir / 'a_share_daily_ddb.json'
        csv_path = base_dir / 'a_share_daily_curated.csv'
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(result.datasets['bars_raw']),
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


def _build_rdbms_payload() -> Dict[str, object]:
    payload = _run_rdbms_etl()
    payload['steps'] = (
        'extract_rdbms',
        'transform_bars',
        'load_ddb',
        'load_csv',
    )
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_rdbms_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()

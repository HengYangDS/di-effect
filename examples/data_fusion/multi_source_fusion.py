"""Multi-source fusion PoC: A-share daily bars (RDBMS + CSV) -> DolphinDB + CSV."""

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
from typing import Optional
from typing import Tuple

from di_effect_data.fusion import merge_latest_rows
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

Row = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_multi_source_poc(base_dir: Path, db_path: Path, csv_path: Path) -> PipelineSpec:
    """Build the multi-source fusion pipeline spec rooted at the provided base directory."""
    return _build_multi_source_poc(base_dir, db_path, csv_path)


# ============================================================================
# Helpers
# ============================================================================


def _build_faker(seed: int = 42) -> Optional['Faker']:
    """Build faker."""
    if Faker is None:
        return None
    fake = Faker()
    fake.seed_instance(seed)
    return fake


def _build_source_rows() -> Tuple[List[Row], List[Row], bool]:
    """Build source rows."""
    fake = _build_faker()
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


@step(name='merge_bars', inputs=('bars_rdbms', 'bars_csv'), outputs=('bars_fused',))
def _merge_bars(rdbms_rows: List[Row], csv_rows: List[Row]) -> List[Row]:
    return list(
        merge_latest_rows(
            rdbms_rows,
            csv_rows,
            key_field='bar_id',
            ts_field='updated_at',
        )
    )


def _build_multi_source_poc(base_dir: Path, db_path: Path, csv_path: Path) -> PipelineSpec:
    run_context = build_run_context(trade_date='2026-01-02')
    sql_path = base_dir / 'a_share_daily_bars.sql'
    sql_path.write_text('SELECT * FROM daily_bars', encoding='utf-8')

    extract_rdbms = extract_step(
        name='extract_rdbms',
        source=rdbms_source(table='daily_bars', database=str(db_path)),
        outputs=('bars_rdbms',),
        metadata={'sql.path': str(sql_path), 'sql.dialect': 'mysql'},
    )
    extract_csv = extract_step(
        name='extract_csv',
        source=file_source(path=str(csv_path), fmt='csv', params={'infer_types': True}),
        outputs=('bars_csv',),
    )
    load_ddb = load_step(
        name='load_ddb',
        inputs=('bars_fused',),
        sink=dolphindb_sink(
            database='dfs://warehouse',
            table='a_share_daily_bars_fused',
            path=str(base_dir / 'a_share_daily_bars_fused.json'),
        ),
    )
    load_csv = load_step(
        name='load_csv',
        inputs=('bars_fused',),
        sink=file_sink(path=str(base_dir / 'a_share_daily_bars_fused.csv'), fmt='csv'),
    )

    builder = pipeline(
        'a_share_daily_multi_source_fusion',
        run_context=run_context,
        require_run_context=True,
    ).steps(extract_rdbms, extract_csv, _merge_bars, load_ddb, load_csv)
    return builder.build()


def _run_multi_source_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / 'a_share_daily_bars.db'
        csv_path = base_dir / 'a_share_daily_bars_vendor.csv'
        rdbms_rows, csv_rows, faker_used = _build_source_rows()
        _bootstrap_sqlite(str(db_path), rdbms_rows)
        write_csv(csv_path, csv_rows)

        spec = _build_multi_source_poc(base_dir, db_path, csv_path)
        io_manager = _build_io_manager()
        result = run_pipeline_with_io(spec, io_manager)

        ddb_path = base_dir / 'a_share_daily_bars_fused.json'
        out_csv = base_dir / 'a_share_daily_bars_fused.csv'
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': {
                'rdbms': len(result.datasets['bars_rdbms']),
                'csv': len(result.datasets['bars_csv']),
            },
            'rows_fused': len(result.datasets['bars_fused']),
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


def _build_multi_source_payload() -> Dict[str, object]:
    payload = _run_multi_source_etl()
    payload['steps'] = (
        'extract_rdbms',
        'extract_csv',
        '_merge_bars',
        'load_ddb',
        'load_csv',
    )
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_multi_source_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('rows_fused:', payload['rows_fused'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print('faker_used:', payload['faker_used'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()

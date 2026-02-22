"""A-share minute bar pipeline (mid-frequency intraday features)."""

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
from typing import Tuple

from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.io_spec.files import file_sink
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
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


@step(inputs=('minute_bars',), outputs=('minute_features',))
def compute_minute_features(rows: Iterable[Row]) -> List[Row]:
    """Compute minute-level VWAP features from minute bars."""
    grouped: Dict[Tuple[str, str], Dict[str, float]] = {}
    for row in rows:
        symbol = str(row['symbol'])
        trade_date = _split_date(str(row['trade_dt']))
        key = (trade_date, symbol)
        entry = grouped.setdefault(key, {'amount': 0.0, 'volume': 0.0})
        entry['amount'] += float(row['amount'])
        entry['volume'] += float(row['volume'])

    output: List[Row] = []
    for (trade_date, symbol), stats in grouped.items():
        vwap = stats['amount'] / stats['volume'] if stats['volume'] else 0.0
        output.append(
            {
                'trade_date': trade_date,
                'symbol': symbol,
                'vwap': round(vwap, 6),
                'amount': round(stats['amount'], 2),
                'volume': round(stats['volume'], 2),
            }
        )
    return output


def build_a_share_minute_poc(base_dir: Path) -> PipelineSpec:
    """Build the minute-feature pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date='2024-01-02', frequency='1m')
    output_dir = base_dir / 'out'
    output_dir.mkdir(parents=True, exist_ok=True)

    minute_bars = extract_step(
        name='extract_minute_bars',
        source=rdbms_source(table='minute_bars', database=str(base_dir / 'a_share_minute.db')),
        outputs=('minute_bars',),
    )
    features_csv = load_step(
        name='load_minute_features',
        inputs=('minute_features',),
        sink=file_sink(path=str(output_dir / 'minute_features.csv'), fmt='csv'),
    )

    builder = pipeline(
        'a_share_minute_features',
        run_context=run_context,
        require_run_context=True,
    ).steps(minute_bars, compute_minute_features, features_csv)
    return builder.build()


def run_a_share_minute_poc() -> Dict[str, object]:
    """Run the minute-feature pipeline and return the execution payload."""
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / 'a_share_minute.db'
        _bootstrap_sqlite(str(db_path))
        io_manager = _build_io_manager()
        spec = build_a_share_minute_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        output_dir = base_dir / 'out'
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(result.datasets['minute_bars']),
            'feature_rows': len(result.datasets['minute_features']),
            'sinks_written': {
                'features_csv': (output_dir / 'minute_features.csv').exists(),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def build_a_share_minute_payload() -> Dict[str, object]:
    """Build the demo payload for the minute-feature example."""
    return run_a_share_minute_poc()


# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_sqlite(db_path: str) -> None:
    """Bootstrap SQLite."""
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('DROP TABLE IF EXISTS minute_bars')
        cursor.execute(
            'CREATE TABLE minute_bars (trade_dt TEXT, symbol TEXT, price REAL, volume REAL, amount REAL)'
        )
        rows = [
            ('2024-01-02 09:31', '000001.SZ', 10.0, 100.0, 1000.0),
            ('2024-01-02 09:32', '000001.SZ', 10.1, 200.0, 2020.0),
            ('2024-01-02 09:31', '600000.SH', 12.0, 150.0, 1800.0),
            ('2024-01-02 09:32', '600000.SH', 12.1, 100.0, 1210.0),
        ]
        cursor.executemany(
            'INSERT INTO minute_bars (trade_dt, symbol, price, volume, amount) VALUES (?, ?, ?, ?, ?)',
            rows,
        )
        conn.commit()


def _build_io_manager() -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_rdbms_io(manager)
    register_file_io(manager)
    return manager


def _split_date(trade_dt: str) -> str:
    return trade_dt.split(' ', maxsplit=1)[0]


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_a_share_minute_payload()
    for key, value in payload.items():
        print(key, value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

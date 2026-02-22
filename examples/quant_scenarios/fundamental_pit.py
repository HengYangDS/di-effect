"""A-share mid/low-frequency PIT example (three-statement fundamentals)."""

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
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_data.data_map import build_data_map_snapshot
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
from di_effect_dataeng.checks import check_drift_psi
from di_effect_dataeng.checks import check_row_count
from di_effect_dataeng.io_connectors.registry import register_dolphindb_io
from di_effect_dataeng.io_connectors.registry import register_file_io
from di_effect_dataeng.io_connectors.registry import register_rdbms_io
from di_effect_dataeng.quality.core import DataQualityCheck
from di_effect_dataeng.quality.core import run_quality_checks
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.audit import build_audit_event
from di_effect_governance.catalog import Catalog
from di_effect_governance.catalog import CatalogEntry
from di_effect_governance.openlineage import openlineage_run_event
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

Row = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


@step(inputs=('income', 'balance', 'cashflow'), outputs=('fundamentals',))
def merge_fundamentals(
    income: Iterable[Row],
    balance: Iterable[Row],
    cashflow: Iterable[Row],
) -> List[Row]:
    """Merge income, balance, and cashflow rows into a fundamentals view."""
    merged: Dict[Tuple[str, str, str], Row] = {}
    for row in income:
        key = _pit_key(row)
        merged[key] = {
            'symbol': row['symbol'],
            'report_end': row['report_end'],
            'ann_date': row['ann_date'],
            'net_income': row['net_income'],
        }
    for row in balance:
        key = _pit_key(row)
        merged.setdefault(
            key,
            {
                'symbol': row['symbol'],
                'report_end': row['report_end'],
                'ann_date': row['ann_date'],
            },
        )
        merged[key]['total_equity'] = row['total_equity']
    for row in cashflow:
        key = _pit_key(row)
        merged.setdefault(
            key,
            {
                'symbol': row['symbol'],
                'report_end': row['report_end'],
                'ann_date': row['ann_date'],
            },
        )
        merged[key]['operating_cashflow'] = row['operating_cashflow']
    return list(merged.values())


@step(inputs=('fundamentals',), outputs=('fundamentals_pit',))
def build_fundamental_pit(rows: Iterable[Row]) -> List[Row]:
    """Build PIT-aligned fundamentals with validity windows."""
    grouped: Dict[str, List[Row]] = {}
    for row in rows:
        grouped.setdefault(str(row['symbol']), []).append(dict(row))

    output: List[Row] = []
    for symbol, items in grouped.items():
        items.sort(key=lambda r: str(r['ann_date']))
        for idx, row in enumerate(items):
            next_row = items[idx + 1] if idx + 1 < len(items) else None
            valid_from = str(row['ann_date'])
            valid_to = str(next_row['ann_date']) if next_row else None
            output.append(
                {
                    **row,
                    'symbol': symbol,
                    'valid_from': valid_from,
                    'valid_to': valid_to,
                }
            )
    return output


@step(inputs=('prices',), outputs=('prices_quality',))
def validate_prices_quality(prices: Iterable[Row]) -> Dict[str, object]:
    """Validate price rows with schema and row-count checks."""
    return _quality_report(
        prices,
        expected=('trade_date', 'symbol', 'open', 'close'),
    )


@step(inputs=('prices', 'fundamentals_pit'), outputs=('factors',))
def compute_factors(prices: Iterable[Row], fundamentals_pit: Iterable[Row]) -> List[Row]:
    """Compute PIT-aligned factor rows from prices and fundamentals."""
    pit_index: Dict[str, List[Row]] = {}
    for row in fundamentals_pit:
        pit_index.setdefault(str(row['symbol']), []).append(dict(row))
    for rows in pit_index.values():
        rows.sort(key=lambda r: str(r['valid_from']))

    output: List[Row] = []
    for price in prices:
        symbol = str(price['symbol'])
        trade_date = str(price['trade_date'])
        candidates = pit_index.get(symbol, [])
        pit_row = _select_pit(candidates, trade_date)
        if pit_row is None:
            continue
        net_income = float(pit_row.get('net_income') or 0.0)
        total_equity = float(pit_row.get('total_equity') or 1.0)
        operating_cashflow = float(pit_row.get('operating_cashflow') or 0.0)
        roe = net_income / total_equity if total_equity else 0.0
        ocf_ratio = operating_cashflow / total_equity if total_equity else 0.0
        output.append(
            {
                'trade_date': trade_date,
                'symbol': symbol,
                'close': price['close'],
                'roe': round(roe, 6),
                'ocf_ratio': round(ocf_ratio, 6),
                'report_end': pit_row['report_end'],
                'ann_date': pit_row['ann_date'],
            }
        )
    return output


@step(inputs=('factors', 'prices'), outputs=('backtest',))
def simple_backtest(factors: Iterable[Row], prices: Iterable[Row]) -> Dict[str, List[Row]]:
    """Run a toy factor backtest to generate signals and PnL."""
    by_date: Dict[str, List[Row]] = {}
    for row in factors:
        by_date.setdefault(str(row['trade_date']), []).append(dict(row))

    price_index: Dict[Tuple[str, str], float] = {}
    dates: List[str] = []
    for row in prices:
        trade_date = str(row['trade_date'])
        symbol = str(row['symbol'])
        price_index[(trade_date, symbol)] = float(row['close'])
        if trade_date not in dates:
            dates.append(trade_date)
    dates.sort()

    signals: List[Row] = []
    pnl: List[Row] = []
    for idx, trade_date in enumerate(dates[:-1]):
        rows = by_date.get(trade_date, [])
        if not rows:
            continue
        rows.sort(key=lambda r: float(r['roe']), reverse=True)
        top = rows[0]
        next_date = dates[idx + 1]
        entry = price_index.get((trade_date, top['symbol']))
        exit_price = price_index.get((next_date, top['symbol']))
        if entry is None or exit_price is None:
            continue
        signals.append(
            {
                'trade_date': trade_date,
                'symbol': top['symbol'],
                'signal': 'long',
                'score': top['roe'],
            }
        )
        pnl.append(
            {
                'trade_date': trade_date,
                'symbol': top['symbol'],
                'next_date': next_date,
                'return': round(exit_price / entry - 1.0, 6),
            }
        )
    return {
        'signals': signals,
        'pnl': pnl,
    }


@step(inputs=('factors',), outputs=('factors_quality',))
def validate_factors_quality(factors: Iterable[Row]) -> Dict[str, object]:
    """Validate factor rows with schema, row-count, and drift checks."""
    rows_list = list(factors)
    base_report = run_quality_checks(
        rows_list,
        [
            check_row_count(min_rows=1),
            _check_columns(
                (
                    'trade_date',
                    'symbol',
                    'close',
                    'roe',
                    'ocf_ratio',
                    'report_end',
                    'ann_date',
                )
            ),
        ],
    )
    if not rows_list:
        return base_report.to_dict()
    reference = [float(row['roe']) for row in rows_list]
    drift_report = run_quality_checks(
        [float(row['roe']) for row in rows_list],
        [check_drift_psi(reference, threshold=0.8)],
    )
    return base_report.merge(drift_report).to_dict()


@step(inputs=('backtest',), outputs=('orders',))
def generate_orders(backtest: Mapping[str, List[Row]]) -> List[Row]:
    """Generate toy orders from backtest signals."""
    orders: List[Row] = []
    signals = backtest.get('signals', [])
    for signal in signals:
        orders.append(
            {
                'trade_date': signal['trade_date'],
                'symbol': signal['symbol'],
                'side': 'BUY',
                'quantity': 1000,
            }
        )
    return orders


@step(inputs=('backtest',), outputs=('pnl',))
def extract_pnl(backtest: Mapping[str, List[Row]]) -> List[Row]:
    """Extract PnL rows from the backtest output."""
    return list(backtest.get('pnl', []))


def build_a_share_fundamental_pit_poc(base_dir: Path) -> PipelineSpec:
    """Build the A-share fundamental PIT pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date='2024-01-04')
    source = rdbms_source(database=str(base_dir / 'a_share.db'))
    sinks_dir = base_dir / 'out'
    sinks_dir.mkdir(parents=True, exist_ok=True)

    prices = extract_step(
        name='extract_prices',
        source={**source, 'table': 'daily_prices'},
        outputs=('prices',),
        metadata={
            'schema.name': 'a_share_prices',
            'schema.version': 'v1',
        },
    )
    income = extract_step(
        name='extract_income',
        source={**source, 'table': 'income_statement'},
        outputs=('income',),
        metadata={
            'schema.name': 'a_share_income',
            'schema.version': 'v1',
        },
    )
    balance = extract_step(
        name='extract_balance',
        source={**source, 'table': 'balance_sheet'},
        outputs=('balance',),
        metadata={
            'schema.name': 'a_share_balance',
            'schema.version': 'v1',
        },
    )
    cashflow = extract_step(
        name='extract_cashflow',
        source={**source, 'table': 'cashflow_statement'},
        outputs=('cashflow',),
        metadata={
            'schema.name': 'a_share_cashflow',
            'schema.version': 'v1',
        },
    )

    factor_csv = load_step(
        name='load_factor_csv',
        inputs=('factors',),
        sink=file_sink(str(sinks_dir / 'factors.csv'), fmt='csv'),
    )
    factor_ddb = load_step(
        name='load_factor_ddb',
        inputs=('factors',),
        sink=dolphindb_sink(
            database='dfs://quant',
            table='factor_daily',
            path=str(sinks_dir / 'factors_ddb.json'),
        ),
    )
    orders_csv = load_step(
        name='load_orders_csv',
        inputs=('orders',),
        sink=file_sink(str(sinks_dir / 'orders.csv'), fmt='csv'),
    )
    pnl_json = load_step(
        name='load_pnl_json',
        inputs=('pnl',),
        sink=file_sink(str(sinks_dir / 'pnl.json'), fmt='json'),
    )

    builder = (
        pipeline(
            'a_share_fundamental_pit',
            run_context=run_context,
            require_run_context=True,
        )
        .metadata(
            {
                'ownership.team': 'quant-platform',
                'catalog.tier': 'silver',
                'governance.classification': 'internal',
                'governance.region': 'cn-hk',
                'workload.class': 'batch',
                'release.version': 'v1',
            }
        )
        .steps(
            prices,
            income,
            balance,
            cashflow,
            validate_prices_quality,
            merge_fundamentals,
            build_fundamental_pit,
            compute_factors,
            validate_factors_quality,
            simple_backtest,
            generate_orders,
            extract_pnl,
            factor_csv,
            factor_ddb,
            orders_csv,
            pnl_json,
        )
    )
    return builder.build()


def run_a_share_fundamental_pit(
    *,
    base_dir: Optional[Path] = None,
    keep_artifacts: bool = False,
) -> Dict[str, object]:
    """Run the fundamental PIT pipeline and return the execution payload."""
    if base_dir is None:
        tmpdir = tempfile.mkdtemp()
        base_dir = Path(tmpdir)
        cleanup = True
    else:
        base_dir = Path(base_dir)
        base_dir.mkdir(parents=True, exist_ok=True)
        cleanup = not keep_artifacts
    try:
        db_path = base_dir / 'a_share.db'
        _bootstrap_sqlite(str(db_path))
        io_manager = _build_io_manager()
        spec = build_a_share_fundamental_pit_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        data_map = build_data_map_snapshot(spec)
        catalog = Catalog()
        price_asset = DataAssetRef(
            name='a_share_prices',
            version='v1',
            owner='quant-platform',
            tags=('prices', 'daily'),
        )
        factor_asset = DataAssetRef(
            name='a_share_factors',
            version='v1',
            owner='quant-platform',
            tags=('factors', 'daily'),
        )
        orders_asset = DataAssetRef(
            name='a_share_orders',
            version='v1',
            owner='quant-platform',
            tags=('orders',),
        )
        catalog.register(
            CatalogEntry(
                asset=price_asset,
                description='Daily OHLC for A-share universe',
                schema={'name': 'a_share_prices', 'version': 'v1'},
            )
        )
        catalog.register(
            CatalogEntry(
                asset=factor_asset,
                description='PIT-aligned fundamental factors',
                schema={'name': 'a_share_factors', 'version': 'v1'},
            )
        )
        catalog.register(
            CatalogEntry(
                asset=orders_asset,
                description='Orders emitted by low-frequency strategy',
                schema={'name': 'a_share_orders', 'version': 'v1'},
            )
        )
        openlineage_event = openlineage_run_event(
            'COMPLETE',
            run_id='a-share-fundamental-demo',
            job_name=spec.name,
            inputs=('prices', 'fundamentals_pit'),
            outputs=('factors', 'orders'),
        )
        audit_event = build_audit_event(
            'publish',
            actor='quant-platform',
            asset=factor_asset,
            run_id='a-share-fundamental-demo',
            metadata={'source': 'pipeline'},
        )
        sinks_dir = base_dir / 'out'
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(result.datasets['prices']),
            'pit_rows': len(result.datasets['fundamentals_pit']),
            'factor_rows': len(result.datasets['factors']),
            'signal_rows': len(result.datasets['backtest']['signals']),
            'pnl_rows': len(result.datasets['backtest']['pnl']),
            'orders_rows': len(result.datasets['orders']),
            'quality_reports': {
                'prices': result.datasets.get('prices_quality'),
                'factors': result.datasets.get('factors_quality'),
            },
            'data_map': data_map,
            'catalog_entries': [entry.asset.key for entry in catalog.list_entries()],
            'openlineage_event': openlineage_event,
            'audit_event': audit_event,
            'sinks_written': {
                'factor_csv': (sinks_dir / 'factors.csv').exists(),
                'factor_ddb': (sinks_dir / 'factors_ddb.json').exists(),
                'orders_csv': (sinks_dir / 'orders.csv').exists(),
                'pnl_json': (sinks_dir / 'pnl.json').exists(),
            },
            'artifacts_dir': str(base_dir),
        }
    finally:
        if cleanup:
            shutil.rmtree(str(base_dir), ignore_errors=True)


def build_a_share_fundamental_payload() -> Dict[str, object]:
    """Build the demo payload for the fundamental PIT example."""
    return run_a_share_fundamental_pit()


# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_sqlite(db_path: str) -> None:
    """Bootstrap SQLite."""
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('DROP TABLE IF EXISTS daily_prices')
        cursor.execute('DROP TABLE IF EXISTS income_statement')
        cursor.execute('DROP TABLE IF EXISTS balance_sheet')
        cursor.execute('DROP TABLE IF EXISTS cashflow_statement')
        cursor.execute(
            'CREATE TABLE daily_prices (trade_date TEXT, symbol TEXT, open REAL, close REAL)'
        )
        cursor.execute(
            'CREATE TABLE income_statement (symbol TEXT, report_end TEXT, ann_date TEXT, net_income REAL)'
        )
        cursor.execute(
            'CREATE TABLE balance_sheet (symbol TEXT, report_end TEXT, ann_date TEXT, total_equity REAL)'
        )
        cursor.execute(
            'CREATE TABLE cashflow_statement (symbol TEXT, report_end TEXT, ann_date TEXT, operating_cashflow REAL)'
        )

        prices = [
            ('2024-01-02', '000001.SZ', 10.0, 10.5),
            ('2024-01-03', '000001.SZ', 10.6, 10.4),
            ('2024-01-04', '000001.SZ', 10.4, 10.8),
            ('2024-01-02', '600000.SH', 12.0, 12.2),
            ('2024-01-03', '600000.SH', 12.3, 12.1),
            ('2024-01-04', '600000.SH', 12.1, 12.5),
        ]
        cursor.executemany(
            'INSERT INTO daily_prices (trade_date, symbol, open, close) VALUES (?, ?, ?, ?)',
            prices,
        )

        income_rows = [
            ('000001.SZ', '2023-09-30', '2023-10-30', 120.0),
            ('000001.SZ', '2023-12-31', '2024-04-20', 150.0),
            ('600000.SH', '2023-09-30', '2023-10-28', 200.0),
            ('600000.SH', '2023-12-31', '2024-04-18', 230.0),
        ]
        balance_rows = [
            ('000001.SZ', '2023-09-30', '2023-10-30', 800.0),
            ('000001.SZ', '2023-12-31', '2024-04-20', 820.0),
            ('600000.SH', '2023-09-30', '2023-10-28', 1500.0),
            ('600000.SH', '2023-12-31', '2024-04-18', 1530.0),
        ]
        cashflow_rows = [
            ('000001.SZ', '2023-09-30', '2023-10-30', 90.0),
            ('000001.SZ', '2023-12-31', '2024-04-20', 110.0),
            ('600000.SH', '2023-09-30', '2023-10-28', 160.0),
            ('600000.SH', '2023-12-31', '2024-04-18', 180.0),
        ]
        cursor.executemany(
            'INSERT INTO income_statement (symbol, report_end, ann_date, net_income) VALUES (?, ?, ?, ?)',
            income_rows,
        )
        cursor.executemany(
            'INSERT INTO balance_sheet (symbol, report_end, ann_date, total_equity) VALUES (?, ?, ?, ?)',
            balance_rows,
        )
        cursor.executemany(
            'INSERT INTO cashflow_statement (symbol, report_end, ann_date, operating_cashflow) VALUES (?, ?, ?, ?)',
            cashflow_rows,
        )
        conn.commit()


def _build_io_manager() -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_rdbms_io(manager)
    register_dolphindb_io(manager)
    register_file_io(manager)
    return manager


def _check_columns(expected: Tuple[str, ...]) -> DataQualityCheck:
    """Return check columns."""
    expected_set = set(expected)

    def predicate(rows: Iterable[Row]) -> bool:
        rows_list = list(rows)
        if not rows_list:
            raise ValueError('schema check requires non-empty rows')
        first = rows_list[0]
        if not isinstance(first, Mapping):
            raise TypeError('schema check requires mapping rows')
        columns = set(first.keys())
        missing = sorted(expected_set - columns)
        if missing:
            raise ValueError('schema mismatch: missing=' + ','.join(missing))
        return True

    return DataQualityCheck(
        name='schema',
        predicate=predicate,
        message='schema mismatch',
        code='schema',
    )


def _quality_report(rows: Iterable[Row], expected: Tuple[str, ...]) -> Dict[str, object]:
    """Build quality report."""
    rows_list = list(rows)
    checks = [
        check_row_count(min_rows=1),
        _check_columns(expected),
    ]
    report = run_quality_checks(rows_list, checks)
    return report.to_dict()


def _pit_key(row: Mapping[str, object]) -> Tuple[str, str, str]:
    """Build pit key."""
    return (str(row['symbol']), str(row['report_end']), str(row['ann_date']))


def _select_pit(
    rows: List[Row],
    trade_date: str,
) -> Optional[Row]:
    """Select pit."""
    for row in rows:
        valid_from = str(row['valid_from'])
        valid_to = row.get('valid_to')
        if trade_date < valid_from:
            continue
        if valid_to and trade_date >= str(valid_to):
            continue
        return row
    return None


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_a_share_fundamental_payload()
    for key, value in payload.items():
        print(key, value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

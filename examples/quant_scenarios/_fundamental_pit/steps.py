"""Pipeline steps for the fundamental PIT example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.quality.builtin import check_drift_psi
from di_effect_data.quality.builtin import check_row_count
from di_effect_data.quality.definitions import run_quality_checks
from examples.quant_scenarios._fundamental_pit.quality import _check_columns
from examples.quant_scenarios._fundamental_pit.quality import _quality_report
from examples.quant_scenarios._fundamental_pit.types import Row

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
def validate_prices_quality(prices: Iterable[Row]) -> Mapping[str, object]:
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
def validate_factors_quality(factors: Iterable[Row]) -> Mapping[str, object]:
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


# ============================================================================
# Private Helpers
# ============================================================================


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

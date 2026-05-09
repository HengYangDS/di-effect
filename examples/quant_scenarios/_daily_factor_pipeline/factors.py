"""Factor and quality helpers for the quant daily factor example.

Responsibility: Compute factors and quality reports.
Usage: Imported by pipeline, orchestration, and tests.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping

from di_effect_data.cdc.events.normalize import parse_ts
from di_effect_data.quality.builtin import resolve_quality_checks
from di_effect_data.quality.definitions import run_quality_checks
from examples.quant_scenarios._daily_factor_pipeline.types import FactorRow
from examples.quant_scenarios._daily_factor_pipeline.types import Row

# ============================================================================
# Private Helpers
# ============================================================================


def _select_as_of_rows(rows: Iterable[Row], *, as_of_ts: str) -> List[Row]:
    """Select as of rows."""
    as_of = parse_ts(as_of_ts)
    selected: List[Row] = []
    for row in rows:
        if row.get('op') == 'd':
            continue
        valid_from = row.get('valid_from_ts')
        valid_to = row.get('valid_to_ts')
        if not valid_from or not valid_to:
            continue
        if parse_ts(str(valid_from)) <= as_of < parse_ts(str(valid_to)):
            selected.append(row)
    return selected


def _compute_factors(rows: Iterable[Row], *, trade_date: str, as_of_ts: str) -> Dict[str, object]:
    """Compute factors."""
    current = [
        row
        for row in _select_as_of_rows(rows, as_of_ts=as_of_ts)
        if row.get('trade_date') == trade_date
    ]
    if not current:
        return {'rows': [], 'stats': {'mu': 0.0, 'sigma': 0.0}, 'as_of_ts': as_of_ts}
    returns = [(row['symbol'], float(row['close']) / float(row['open']) - 1.0) for row in current]
    values = [item[1] for item in returns]
    mu = sum(values) / float(len(values))
    variance = sum((value - mu) ** 2 for value in values) / float(len(values))
    sigma = variance**0.5 or 1.0
    factor_rows: List[FactorRow] = [
        {
            'trade_date': trade_date,
            'symbol': symbol,
            'ret': ret,
            'zscore': (ret - mu) / sigma,
        }
        for symbol, ret in returns
    ]
    return {
        'rows': factor_rows,
        'stats': {'mu': mu, 'sigma': sigma, 'count': len(factor_rows)},
        'as_of_ts': as_of_ts,
    }


def _factor_stats_from_rows(rows: Iterable[Mapping[str, object]]) -> Dict[str, object]:
    """Return factor stats from rows."""
    values = [float(row.get('ret') or 0.0) for row in rows]
    if not values:
        return {'mu': 0.0, 'sigma': 0.0, 'count': 0}
    mu = sum(values) / float(len(values))
    variance = sum((value - mu) ** 2 for value in values) / float(len(values))
    sigma = variance**0.5 or 1.0
    return {'mu': mu, 'sigma': sigma, 'count': len(values)}


def _quality_snapshot_report(rows: Iterable[Mapping[str, object]]) -> Dict[str, object]:
    """Build quality snapshot report."""
    checks = resolve_quality_checks(
        ('row_count', 'schema'),
        params={
            'row_count': {'min_rows': 1},
            'schema': {
                'expected': [
                    'trade_date',
                    'symbol',
                    'open',
                    'close',
                    'volume',
                    'updated_at',
                    'note',
                ],
                'allow_extra': False,
            },
        },
    )
    return run_quality_checks(list(rows), checks).to_dict()


def _quality_factor_report(rows: Iterable[Mapping[str, object]]) -> Dict[str, object]:
    """Build quality factor report."""
    checks = resolve_quality_checks(
        ('row_count', 'schema'),
        params={
            'row_count': {'min_rows': 1},
            'schema': {
                'expected': ['trade_date', 'symbol', 'ret', 'zscore'],
                'allow_extra': False,
            },
        },
    )
    return run_quality_checks(list(rows), checks).to_dict()

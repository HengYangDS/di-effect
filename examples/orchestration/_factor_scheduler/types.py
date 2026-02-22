"""Domain types for the factor scheduler example."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from typing import List

from di_effect_compat.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class FactorConfig:
    """Configuration for factor calculation.

    Attributes:
        universe: Stock universe (e.g., 'hs300', 'zz500', 'all_a_share').
        factors: List of factor names to calculate (e.g., ['momentum', 'value']).
        lookback_days: Historical data window (e.g., 20 for 20-day momentum).
        target_date: Calculation target date (e.g., '2024-01-15').
    """

    universe: str
    factors: List[str]
    lookback_days: int
    target_date: date


@frozen
class FactorResult:
    """Result of factor calculation.

    Attributes:
        factor_name: Name of the calculated factor (e.g., 'momentum_20d').
        stock_count: Number of stocks processed.
        calculation_time_ms: Time taken for calculation in milliseconds.
        status: Calculation status ('success', 'partial_success', 'failed').
    """

    factor_name: str
    stock_count: int
    calculation_time_ms: float
    status: str

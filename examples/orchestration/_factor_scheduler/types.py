"""Domain types for the factor scheduler example."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from typing import List

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class FactorConfig:
    """Configuration for factor calculation.

    Fields:
        universe (str): Stock universe (e.g., 'hs300', 'zz500', 'all_a_share').
        factors (List[str]): Factor names to calculate (e.g., ['momentum', 'value']).
        lookback_days (int): Historical data window.
        target_date (date): Calculation target date.
    """

    universe: str
    factors: List[str]
    lookback_days: int
    target_date: date


@frozen
class FactorResult:
    """Result of factor calculation.

    Fields:
        factor_name (str): Name of the calculated factor.
        stock_count (int): Number of stocks processed.
        calculation_time_ms (float): Time taken for calculation in milliseconds.
        status (str): Calculation status.
    """

    factor_name: str
    stock_count: int
    calculation_time_ms: float
    status: str

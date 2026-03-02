"""Step definitions for the pipeline steps example."""

# ============================================================================
# Imports
# ============================================================================

import functools
from typing import Dict
from typing import Optional

from di_effect_data.pipeline.steps import step
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Public API
# ============================================================================


@step
def fetch_stock_price(symbol: str) -> float:
    """Fetch current stock price (source step)."""
    prices = {'AAPL': 150.0, 'GOOGL': 2800.0, 'MSFT': 300.0}
    price = prices.get(symbol, 100.0)
    _output().info('fetch_stock_price', symbol=symbol, price=price)
    return price


@step
def fetch_market_index() -> float:
    """Fetch market index value (source step)."""
    index = 4500.0
    _output().info('fetch_market_index', index=index)
    return index


@step
def calculate_pe_ratio(symbol: str, price: float) -> float:
    """Calculate P/E ratio (intermediate step)."""
    earnings = {'AAPL': 6.0, 'GOOGL': 100.0, 'MSFT': 10.0}
    eps = earnings.get(symbol, 5.0)
    pe_ratio = price / eps
    _output().info('calculate_pe_ratio', symbol=symbol, pe_ratio=round(pe_ratio, 2))
    return pe_ratio


@step
def calculate_relative_strength(price: float, market_index: float) -> float:
    """Calculate relative strength vs market (intermediate step)."""
    relative = (price / 100.0) / (market_index / 4000.0)
    _output().info('calculate_relative_strength', relative_strength=round(relative, 4))
    return relative


@step
def generate_recommendation(
    symbol: str,
    pe_ratio: float,
    relative_strength: float,
    risk_tolerance: Optional[str] = None,
) -> Dict[str, object]:
    """Generate investment recommendation (sink step)."""
    risk = risk_tolerance or 'medium'

    if pe_ratio < 20 and relative_strength > 1.0:
        action = 'BUY'
    elif pe_ratio > 30 or relative_strength < 0.8:
        action = 'SELL'
    else:
        action = 'HOLD'

    recommendation = {
        'symbol': symbol,
        'action': action,
        'pe_ratio': pe_ratio,
        'relative_strength': relative_strength,
        'risk_profile': risk,
    }

    _output().info('generate_recommendation', symbol=symbol, action=action)
    return recommendation


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.pipeline_steps')

"""Step definitions for the pipeline steps example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.markers.injection import Param
from di_effect_data.pipeline.dsl.steps import step
from examples._runtime.output import example_output

# ============================================================================
# Public API
# ============================================================================

_STOCK_PRICES = {"AAPL": 150.0, "GOOGL": 2800.0, "MSFT": 300.0}
_EARNINGS_PER_SHARE = {"AAPL": 6.0, "GOOGL": 100.0, "MSFT": 10.0}
_MARKET_INDEX = 4500.0


@step(outputs=("price",))
def fetch_stock_price(symbol: Param[str]) -> float:
    """Fetch current stock price (source step)."""
    price = stock_price_for(symbol)
    example_output("di-effect.examples.pipeline_steps").info(
        "fetch_stock_price", symbol=symbol, price=price
    )
    return price


@step(outputs=("market_index",))
def fetch_market_index() -> float:
    """Fetch market index value (source step)."""
    index = market_index_value()
    example_output("di-effect.examples.pipeline_steps").info("fetch_market_index", index=index)
    return index


@step(inputs=("price",), outputs=("pe_ratio",))
def calculate_pe_ratio(symbol: Param[str], price: Param[float]) -> float:
    """Calculate P/E ratio (intermediate step)."""
    eps = earnings_per_share_for(symbol)
    pe_ratio = price / eps
    example_output("di-effect.examples.pipeline_steps").info(
        "calculate_pe_ratio", symbol=symbol, pe_ratio=round(pe_ratio, 2)
    )
    return pe_ratio


@step(inputs=("price", "market_index"), outputs=("relative_strength",))
def calculate_relative_strength(price: Param[float], market_index: Param[float]) -> float:
    """Calculate relative strength vs market (intermediate step)."""
    relative = (price / 100.0) / (market_index / 4000.0)
    example_output("di-effect.examples.pipeline_steps").info(
        "calculate_relative_strength", relative_strength=round(relative, 4)
    )
    return relative


@step(inputs=("pe_ratio", "relative_strength"))
def generate_recommendation(
    symbol: Param[str],
    pe_ratio: Param[float],
    relative_strength: Param[float],
    risk_tolerance: Param[str | None] = None,
) -> dict[str, object]:
    """Generate investment recommendation (sink step)."""
    risk = risk_tolerance or "medium"

    if pe_ratio < 20 and relative_strength > 1.0:
        action = "BUY"
    elif pe_ratio > 30 or relative_strength < 0.8:
        action = "SELL"
    else:
        action = "HOLD"

    recommendation = {
        "symbol": symbol,
        "action": action,
        "pe_ratio": pe_ratio,
        "relative_strength": relative_strength,
        "risk_profile": risk,
    }

    example_output("di-effect.examples.pipeline_steps").info(
        "generate_recommendation", symbol=symbol, action=action
    )
    return recommendation


def stock_price_for(symbol: str) -> float:
    """Return the deterministic example stock price."""
    return _STOCK_PRICES.get(symbol, 100.0)


def earnings_per_share_for(symbol: str) -> float:
    """Return the deterministic example earnings-per-share value."""
    return _EARNINGS_PER_SHARE.get(symbol, 5.0)


def market_index_value() -> float:
    """Return the deterministic example market index value."""
    return _MARKET_INDEX

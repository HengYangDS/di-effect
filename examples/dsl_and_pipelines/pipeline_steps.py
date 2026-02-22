"""
Pipeline Steps - Step Composition and Dependencies

This example demonstrates advanced pipeline concepts:
- Automatic dependency resolution from type signatures
- Parallel execution of independent steps
- Multiple input dependencies with automatic wiring
- Optional parameters with sensible defaults
- DAG-based execution order optimization
- Intermediate results flow between steps

Architecture: Steps form a Directed Acyclic Graph (DAG) where:
- Source steps depend only on pipeline inputs
- Intermediate steps depend on outputs of source steps
- Sink steps depend on outputs of all prior steps
- Independent steps execute in parallel for efficiency

Run: python -m examples.dsl_and_pipelines.pipeline_steps
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_data.runtime as runtime_module
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step

# ============================================================================
# Step Definitions - Financial Data Pipeline Example
# ============================================================================


@step
def fetch_stock_price(symbol: str) -> float:
    """
    Fetch current stock price (Source Step).

    Dependencies:
        symbol: str - Pipeline input parameter

    Returns:
        float - Current stock price

    This is a source step - it only depends on pipeline inputs.
    Can execute immediately when pipeline starts.
    """
    # Simulate fetching price from market data API
    prices = {'AAPL': 150.0, 'GOOGL': 2800.0, 'MSFT': 300.0}
    price = prices.get(symbol, 100.0)
    print(f'  [fetch_stock_price] {symbol} = ${price}')
    return price


@step
def fetch_market_index() -> float:
    """
    Fetch market index value (Source Step).

    Dependencies:
        None - Pure source step with no dependencies

    Returns:
        float - Market index value

    Another source step - independent of other steps.
    Executes in parallel with fetch_stock_price for efficiency.
    """
    index = 4500.0  # Simulate S&P 500
    print(f'  [fetch_market_index] S&P 500 = {index}')
    return index


@step
def calculate_pe_ratio(symbol: str, price: float) -> float:
    """
    Calculate P/E ratio (Intermediate Step).

    Dependencies:
        symbol: str - Pipeline input parameter
        price: float - Output from fetch_stock_price step

    Returns:
        float - Price-to-earnings ratio

    This step waits for fetch_stock_price to complete before executing.
    Dependencies are automatically wired by matching parameter types.
    """
    # Simulate earnings data lookup from fundamentals database
    earnings = {'AAPL': 6.0, 'GOOGL': 100.0, 'MSFT': 10.0}
    eps = earnings.get(symbol, 5.0)
    pe_ratio = price / eps
    print(f'  [calculate_pe_ratio] {symbol} P/E = {pe_ratio:.2f}')
    return pe_ratio


@step
def calculate_relative_strength(price: float, market_index: float) -> float:
    """
    Calculate relative strength vs market (Intermediate Step).

    Dependencies:
        price: float - Output from fetch_stock_price step
        market_index: float - Output from fetch_market_index step

    Returns:
        float - Relative strength indicator (normalized ratio)

    This step demonstrates multi-dependency resolution:
    - Waits for BOTH fetch_stock_price AND fetch_market_index
    - Executes once both dependencies are available
    - Shows automatic dependency graph traversal
    """
    relative = (price / 100.0) / (market_index / 4000.0)
    print(f'  [calculate_relative_strength] Relative strength = {relative:.4f}')
    return relative


@step
def generate_recommendation(
    symbol: str,
    pe_ratio: float,
    relative_strength: float,
    risk_tolerance: Optional[str] = None,
) -> dict:
    """
    Generate investment recommendation (Sink Step).

    Dependencies:
        symbol: str - Pipeline input parameter
        pe_ratio: float - Output from calculate_pe_ratio step
        relative_strength: float - Output from calculate_relative_strength step
        risk_tolerance: Optional[str] - Optional pipeline input (defaults to None)

    Returns:
        dict - Investment recommendation with action and metrics

    This is a sink step - it produces the final pipeline output.
    Demonstrates optional parameters with default values.
    Executes only after all prior steps complete.
    """
    risk = risk_tolerance or 'medium'

    # Simple recommendation logic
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

    print(f'  [generate_recommendation] {symbol}: {action}')
    return recommendation


# ============================================================================
# Pipeline Construction
# ============================================================================


def build_analysis_pipeline():
    """
    Build a stock analysis pipeline.

    Execution DAG (automatic dependency resolution from type signatures):
    ```
    Inputs: symbol, risk_tolerance (optional)

    symbol ──> fetch_stock_price ──> price ──┬──> calculate_pe_ratio ──┐
                                             │         (needs symbol)  │
                                             │                         │
                                             └──> calculate_relative_strength
                                                  (needs price + market_index)
                                                                    ▲
                                                                    │
               fetch_market_index ──> market_index ─────────────────┘

    All outputs ──> generate_recommendation (needs symbol + pe_ratio +
                                             relative_strength + risk_tolerance)
    ```

    Key insights:
    - fetch_stock_price and fetch_market_index run in parallel (independent)
    - calculate_pe_ratio needs: symbol (input) + price (from fetch_stock_price)
    - calculate_relative_strength needs: price + market_index (waits for both)
    - generate_recommendation is the sink step (waits for all dependencies)
    """
    return (
        pipeline('stock_analysis')
        .steps(
            fetch_stock_price,
            fetch_market_index,
            calculate_pe_ratio,
            calculate_relative_strength,
            generate_recommendation,
        )
        .build()
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate step composition and dependencies."""

    print('=' * 70)
    print('Pipeline Steps - Composition and Dependencies')
    print('=' * 70)
    print()

    # Build the pipeline
    print('[1] Building stock analysis pipeline...')
    spec = build_analysis_pipeline()
    print(f'    Pipeline: {spec.name}')
    print(f'    Steps: {len(spec.steps)}')
    print()

    # Show step dependencies
    print('[2] Step dependency graph:')
    for step_spec in spec.steps:
        deps = [p.name for p in step_spec.computation.signature.parameters if p.name != 'self']
        print(f'    {step_spec.name}')
        print(f'      Depends on: {deps}')
    print()

    # Visualize pipeline
    print('[3] Pipeline visualization (Mermaid):')
    try:
        from di_effect_data.pipeline.plan import export_mermaid

        mermaid = export_mermaid(spec)
        print('    ' + '\n    '.join(mermaid.split('\n')[:10]))  # Show first 10 lines
        print('    ...')
        print('    Tip: Copy full output to https://mermaid.live for visual rendering')
    except ImportError:
        print('    (Visualization requires di_effect_data.pipeline.plan.export_mermaid)')
    print()

    # Run pipeline - Example 1
    print('[4] Running analysis for AAPL (conservative)...')
    result1 = runtime_module.run(
        spec,
        symbol='AAPL',
        risk_tolerance='conservative',
    )
    print(f'    Recommendation: {result1}')
    print()

    # Run pipeline - Example 2
    print('[5] Running analysis for GOOGL (aggressive)...')
    result2 = runtime_module.run(
        spec,
        symbol='GOOGL',
        risk_tolerance='aggressive',
    )
    print(f'    Recommendation: {result2}')
    print()

    print('=' * 70)
    print('Key Takeaways:')
    print('  1. Steps declare dependencies through parameter types')
    print('  2. Execution order is automatically determined from dependencies')
    print('  3. Multiple dependencies are resolved simultaneously')
    print('  4. Optional parameters work with defaults')
    print('  5. The dependency graph forms a DAG (Directed Acyclic Graph)')
    print('=' * 70)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

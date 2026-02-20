"""
Pipeline Steps - Step Composition and Dependencies

This example demonstrates:
- How steps declare dependencies through type signatures
- Multiple input dependencies
- Optional dependencies
- Step execution order
- Intermediate results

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
    Fetch current stock price.

    This is a source step - it only depends on pipeline inputs.
    """
    # Simulate fetching price
    prices = {'AAPL': 150.0, 'GOOGL': 2800.0, 'MSFT': 300.0}
    price = prices.get(symbol, 100.0)
    print(f'  [fetch_stock_price] {symbol} = ${price}')
    return price


@step
def fetch_market_index() -> float:
    """
    Fetch market index value.

    Another source step - independent of other steps.
    """
    index = 4500.0  # Simulate S&P 500
    print(f'  [fetch_market_index] S&P 500 = {index}')
    return index


@step
def calculate_pe_ratio(symbol: str, price: float) -> float:
    """
    Calculate P/E ratio.

    This step depends on:
    - symbol (from pipeline input)
    - price (from fetch_stock_price step)

    Notice: Dependencies are declared through parameter types.
    """
    # Simulate earnings data
    earnings = {'AAPL': 6.0, 'GOOGL': 100.0, 'MSFT': 10.0}
    eps = earnings.get(symbol, 5.0)
    pe_ratio = price / eps
    print(f'  [calculate_pe_ratio] {symbol} P/E = {pe_ratio:.2f}')
    return pe_ratio


@step
def calculate_relative_strength(price: float, market_index: float) -> float:
    """
    Calculate relative strength vs market.

    This step depends on:
    - price (from fetch_stock_price)
    - market_index (from fetch_market_index)

    Multiple dependencies are automatically resolved.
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
    Generate investment recommendation.

    This step depends on:
    - symbol (pipeline input)
    - pe_ratio (from calculate_pe_ratio)
    - relative_strength (from calculate_relative_strength)
    - risk_tolerance (optional pipeline input with default)

    This is a sink step - it produces the final output.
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
# Execution
# ============================================================================


def main():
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


if __name__ == '__main__':
    main()

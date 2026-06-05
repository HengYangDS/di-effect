"""Demo helpers for the pipeline steps example."""

# ============================================================================
# Imports
# ============================================================================

import inspect

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.plan.runner import run_pipeline_locally
from examples._runtime.output import example_output
from examples.pipeline_dsl._pipeline_steps.steps import calculate_pe_ratio
from examples.pipeline_dsl._pipeline_steps.steps import calculate_relative_strength
from examples.pipeline_dsl._pipeline_steps.steps import earnings_per_share_for
from examples.pipeline_dsl._pipeline_steps.steps import fetch_market_index
from examples.pipeline_dsl._pipeline_steps.steps import fetch_stock_price
from examples.pipeline_dsl._pipeline_steps.steps import generate_recommendation
from examples.pipeline_dsl._pipeline_steps.steps import market_index_value
from examples.pipeline_dsl._pipeline_steps.steps import stock_price_for

# ============================================================================
# Public API
# ============================================================================


def build_analysis_pipeline() -> object:
    """Build a stock analysis pipeline."""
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


def show_dependency_graph(spec: object) -> None:
    """Print inferred step dependencies."""
    output = example_output('di-effect.examples.pipeline_steps')
    output.info('[2] Step IO graph and local Param inputs:')
    for step_spec in spec.steps:
        params = _step_param_names(step_spec)
        output.info(
            'step',
            name=step_spec.name,
            inputs=list(step_spec.inputs),
            outputs=list(step_spec.outputs),
            params=params,
        )
    output.info('Edges: {edges}', edges=list(spec.edges))
    output.blank()


def show_visualization(spec: object) -> None:
    """Render the pipeline spec as a Mermaid preview."""
    output = example_output('di-effect.examples.pipeline_steps')
    output.info('[3] Pipeline visualization (Mermaid):')
    try:
        from di_effect_data.pipeline.plan.render import export_mermaid

        mermaid = export_mermaid(spec)
        preview = '\n'.join(mermaid.split('\n')[:10]) + '\n...'
        output.block(preview)
        output.info('Tip: Copy full output to https://mermaid.live for visual rendering')
    except ImportError:
        output.info('Visualization requires di_effect_data.pipeline.plan.render.export_mermaid')
    output.blank()


def run_examples(spec: object) -> None:
    """Run the pipeline with sample inputs."""
    output = example_output('di-effect.examples.pipeline_steps')
    output.info('[4] Running analysis for AAPL (conservative)...')
    results1 = run_pipeline_locally(
        spec,
        overrides=_analysis_inputs('AAPL', 'conservative'),
    )
    output.kv('Recommendation', results1['generate_recommendation'].unwrap())
    output.blank()

    output.info('[5] Running analysis for GOOGL (aggressive)...')
    results2 = run_pipeline_locally(
        spec,
        overrides=_analysis_inputs('GOOGL', 'aggressive'),
    )
    output.kv('Recommendation', results2['generate_recommendation'].unwrap())
    output.blank()


def _step_param_names(step_spec: object) -> list[str]:
    """Return callable parameter names accepted by one step."""
    signature = inspect.signature(step_spec.fn)
    return [
        name
        for name, parameter in signature.parameters.items()
        if parameter.kind
        in (
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        )
    ]


def _analysis_inputs(symbol: str, risk_tolerance: str) -> dict[str, object]:
    """Return explicit local runner inputs for the stock analysis steps."""
    price = stock_price_for(symbol)
    market_index = market_index_value()
    pe_ratio = price / earnings_per_share_for(symbol)
    relative_strength = (price / 100.0) / (market_index / 4000.0)
    return {
        'symbol': symbol,
        'risk_tolerance': risk_tolerance,
        'price': price,
        'market_index': market_index,
        'pe_ratio': pe_ratio,
        'relative_strength': relative_strength,
    }

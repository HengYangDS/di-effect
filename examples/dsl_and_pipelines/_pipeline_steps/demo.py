"""Demo helpers for the pipeline steps example."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_data.runtime as runtime_module
from di_effect_data.pipeline.steps import pipeline

from examples.dsl_and_pipelines._pipeline_steps.steps import calculate_pe_ratio
from examples.dsl_and_pipelines._pipeline_steps.steps import calculate_relative_strength
from examples.dsl_and_pipelines._pipeline_steps.steps import fetch_market_index
from examples.dsl_and_pipelines._pipeline_steps.steps import fetch_stock_price
from examples.dsl_and_pipelines._pipeline_steps.steps import generate_recommendation

# ============================================================================
# Public API
# ============================================================================


def build_analysis_pipeline():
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


def show_dependency_graph(spec) -> None:
    """Print inferred step dependencies."""
    print('[2] Step dependency graph:')
    for step_spec in spec.steps:
        deps = [param.name for param in step_spec.computation.signature.parameters if param.name]
        deps = [name for name in deps if name != 'self']
        print(f'    {step_spec.name}')
        print(f'      Depends on: {deps}')
    print()


def show_visualization(spec) -> None:
    """Render the pipeline spec as a Mermaid preview."""
    print('[3] Pipeline visualization (Mermaid):')
    try:
        from di_effect_data.pipeline.plan import export_mermaid

        mermaid = export_mermaid(spec)
        print('    ' + '\n    '.join(mermaid.split('\n')[:10]))
        print('    ...')
        print('    Tip: Copy full output to https://mermaid.live for visual rendering')
    except ImportError:
        print('    (Visualization requires di_effect_data.pipeline.plan.export_mermaid)')
    print()


def run_examples(spec) -> None:
    """Run the pipeline with sample inputs."""
    print('[4] Running analysis for AAPL (conservative)...')
    result1 = runtime_module.run(
        spec,
        symbol='AAPL',
        risk_tolerance='conservative',
    )
    print(f'    Recommendation: {result1}')
    print()

    print('[5] Running analysis for GOOGL (aggressive)...')
    result2 = runtime_module.run(
        spec,
        symbol='GOOGL',
        risk_tolerance='aggressive',
    )
    print(f'    Recommendation: {result2}')
    print()

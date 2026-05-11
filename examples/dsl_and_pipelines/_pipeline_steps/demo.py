"""Demo helpers for the pipeline steps example."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_data.runtime.context as runtime_module
from di_effect_data.pipeline.dsl.steps import pipeline
from examples._runtime.output import example_output
from examples.dsl_and_pipelines._pipeline_steps.steps import calculate_pe_ratio
from examples.dsl_and_pipelines._pipeline_steps.steps import calculate_relative_strength
from examples.dsl_and_pipelines._pipeline_steps.steps import fetch_market_index
from examples.dsl_and_pipelines._pipeline_steps.steps import fetch_stock_price
from examples.dsl_and_pipelines._pipeline_steps.steps import generate_recommendation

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
    output.info('[2] Step dependency graph:')
    for step_spec in spec.steps:
        deps = [param.name for param in step_spec.computation.signature.parameters if param.name]
        deps = [name for name in deps if name != 'self']
        output.info('step', name=step_spec.name, depends_on=deps)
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
    result1 = runtime_module.run(
        spec,
        symbol='AAPL',
        risk_tolerance='conservative',
    )
    output.kv('Recommendation', result1)
    output.blank()

    output.info('[5] Running analysis for GOOGL (aggressive)...')
    result2 = runtime_module.run(
        spec,
        symbol='GOOGL',
        risk_tolerance='aggressive',
    )
    output.kv('Recommendation', result2)
    output.blank()

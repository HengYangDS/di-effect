"""Runner for the pipeline steps example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.dsl_and_pipelines._pipeline_steps.demo import build_analysis_pipeline
from examples.dsl_and_pipelines._pipeline_steps.demo import run_examples
from examples.dsl_and_pipelines._pipeline_steps.demo import show_dependency_graph
from examples.dsl_and_pipelines._pipeline_steps.demo import show_visualization

# ============================================================================
# Public API
# ============================================================================


def run_pipeline_steps_demo() -> int:
    """Demonstrate step composition and dependencies."""
    output = ConsoleOutput('di-effect.examples.pipeline_steps')
    output.section('Pipeline Steps - Composition and Dependencies')
    output.blank()

    output.info('[1] Building stock analysis pipeline...')
    spec = build_analysis_pipeline()
    output.kv('Pipeline', spec.name)
    output.kv('Steps', len(spec.steps))
    output.blank()

    show_dependency_graph(spec)
    show_visualization(spec)
    run_examples(spec)

    output.section('Key Takeaways')
    output.info('1. Steps declare dependencies through parameter types')
    output.info('2. Execution order is automatically determined from dependencies')
    output.info('3. Multiple dependencies are resolved simultaneously')
    output.info('4. Optional parameters work with defaults')
    output.info('5. The dependency graph forms a DAG (Directed Acyclic Graph)')
    return 0

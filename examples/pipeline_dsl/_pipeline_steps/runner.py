"""Runner for the pipeline steps example."""

# ============================================================================
# Imports
# ============================================================================

from examples._runtime.output import example_module_output
from examples.pipeline_dsl._pipeline_steps.demo import build_analysis_pipeline
from examples.pipeline_dsl._pipeline_steps.demo import run_examples
from examples.pipeline_dsl._pipeline_steps.demo import show_dependency_graph
from examples.pipeline_dsl._pipeline_steps.demo import show_visualization

# ============================================================================
# Public API
# ============================================================================


def run_pipeline_steps_demo() -> int:
    """Demonstrate step composition and dependencies."""
    output = example_module_output(__name__)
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
    output.info('1. Steps use explicit Param[...] inputs for local execution')
    output.info('2. StepSpec inputs/outputs project the graph edges')
    output.info('3. run_pipeline_locally receives explicit overrides for each step input')
    output.info('4. Optional Param defaults work when no override is supplied')
    output.info('5. The pipeline graph remains a deterministic DAG')
    return 0

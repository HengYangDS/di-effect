"""Runner for the pipeline steps example."""

# ============================================================================
# Imports
# ============================================================================

from examples.dsl_and_pipelines._pipeline_steps.demo import build_analysis_pipeline
from examples.dsl_and_pipelines._pipeline_steps.demo import run_examples
from examples.dsl_and_pipelines._pipeline_steps.demo import show_dependency_graph
from examples.dsl_and_pipelines._pipeline_steps.demo import show_visualization

# ============================================================================
# Public API
# ============================================================================


def run_pipeline_steps_demo() -> int:
    """Demonstrate step composition and dependencies."""
    print('=' * 70)
    print('Pipeline Steps - Composition and Dependencies')
    print('=' * 70)
    print()

    print('[1] Building stock analysis pipeline...')
    spec = build_analysis_pipeline()
    print(f'    Pipeline: {spec.name}')
    print(f'    Steps: {len(spec.steps)}')
    print()

    show_dependency_graph(spec)
    show_visualization(spec)
    run_examples(spec)

    print('=' * 70)
    print('Key Takeaways:')
    print('  1. Steps declare dependencies through parameter types')
    print('  2. Execution order is automatically determined from dependencies')
    print('  3. Multiple dependencies are resolved simultaneously')
    print('  4. Optional parameters work with defaults')
    print('  5. The dependency graph forms a DAG (Directed Acyclic Graph)')
    print('=' * 70)
    return 0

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

from examples.dsl_and_pipelines._pipeline_steps.demo import build_analysis_pipeline
from examples.dsl_and_pipelines._pipeline_steps.demo import run_examples
from examples.dsl_and_pipelines._pipeline_steps.demo import show_dependency_graph
from examples.dsl_and_pipelines._pipeline_steps.demo import show_visualization
from examples.dsl_and_pipelines._pipeline_steps.runner import run_pipeline_steps_demo
from examples.dsl_and_pipelines._pipeline_steps.steps import calculate_pe_ratio
from examples.dsl_and_pipelines._pipeline_steps.steps import calculate_relative_strength
from examples.dsl_and_pipelines._pipeline_steps.steps import fetch_market_index
from examples.dsl_and_pipelines._pipeline_steps.steps import fetch_stock_price
from examples.dsl_and_pipelines._pipeline_steps.steps import generate_recommendation

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_analysis_pipeline',
    'calculate_pe_ratio',
    'calculate_relative_strength',
    'fetch_market_index',
    'fetch_stock_price',
    'generate_recommendation',
    'run_examples',
    'run_pipeline_steps_demo',
    'show_dependency_graph',
    'show_visualization',
]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate step composition and dependencies."""
    return run_pipeline_steps_demo()


if __name__ == '__main__':
    raise SystemExit(main())

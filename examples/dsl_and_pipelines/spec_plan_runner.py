"""
Spec/Plan/Runner - Separation of Concerns

This example demonstrates the core di-effect pattern:
- Spec: Declarative "what to do" (portable, serializable)
- Plan: Compiled "how to do it" (optimized, validated)
- Runner: Execution engine "do it" (runtime-specific)

This separation enables:
- Testing specs without execution
- Multiple runtime targets (local, Airflow, Dagster)
- Compile-time validation and optimization

Run: python -m examples.dsl_and_pipelines.spec_plan_runner
"""

# ============================================================================
# Imports
# ============================================================================

from examples.dsl_and_pipelines._spec_plan_runner.demo import build_etl_spec
from examples.dsl_and_pipelines._spec_plan_runner.demo import demonstrate_direct_execution
from examples.dsl_and_pipelines._spec_plan_runner.demo import demonstrate_plan_compilation
from examples.dsl_and_pipelines._spec_plan_runner.demo import demonstrate_plan_execution
from examples.dsl_and_pipelines._spec_plan_runner.demo import demonstrate_visualization
from examples.dsl_and_pipelines._spec_plan_runner.runner import run_spec_plan_demo
from examples.dsl_and_pipelines._spec_plan_runner.steps import extract_data
from examples.dsl_and_pipelines._spec_plan_runner.steps import filter_category
from examples.dsl_and_pipelines._spec_plan_runner.steps import load_data
from examples.dsl_and_pipelines._spec_plan_runner.steps import transform_data

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_etl_spec',
    'demonstrate_direct_execution',
    'demonstrate_plan_compilation',
    'demonstrate_plan_execution',
    'demonstrate_visualization',
    'extract_data',
    'filter_category',
    'load_data',
    'run_spec_plan_demo',
    'transform_data',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate Spec/Plan/Runner separation."""
    run_spec_plan_demo()


if __name__ == '__main__':
    main()

"""Pipeline Steps - Step Composition and Dependencies.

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

Run: di-effect repo workflow examples
"""

# ============================================================================
# Imports
# ============================================================================

from examples.dsl_and_pipelines._pipeline_steps.runner import run_pipeline_steps_demo

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate step composition and dependencies."""
    return run_pipeline_steps_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

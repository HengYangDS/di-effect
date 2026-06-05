"""Pipeline DSL step dependency example.

Responsibility:
    Demonstrate step composition, dependency graph projection, and local execution order.
Usage:
    Run with ``di-effect repo workflow examples --example examples.pipeline_dsl.pipeline_steps``.
Boundary:
    Pipeline step graph behavior only; scheduler integration stays outside this example.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.pipeline_dsl._pipeline_steps.runner import run_pipeline_steps_demo

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return run_pipeline_steps_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

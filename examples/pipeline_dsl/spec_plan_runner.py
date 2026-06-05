"""Pipeline DSL spec, plan, and runner separation example.

Responsibility:
    Demonstrate spec construction, plan compilation, and local runner execution boundaries.
Usage:
    Run with ``di-effect repo workflow examples --example examples.pipeline_dsl.spec_plan_runner``.
Boundary:
    Local spec/plan/runner behavior only; provider adapters consume projections elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.pipeline_dsl._spec_plan_runner.runner import run_spec_plan_demo

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the example."""
    run_spec_plan_demo()
    return 0


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

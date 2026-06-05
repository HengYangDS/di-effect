"""Data-platform factor scheduler example.

Responsibility:
    Demonstrate service orchestration for factor calculation through dependency injection.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.orchestration.factor_scheduler``.
Boundary:
    Local scheduler and service doubles only; target schedulers and engines stay outside support.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.data_platform.orchestration._factor_scheduler.runner import run_factor_scheduler_demo

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return run_factor_scheduler_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

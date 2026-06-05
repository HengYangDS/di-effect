"""Data-platform factor scheduler example with DI.

Subject: service orchestration for the quant-like data-platform workflow.
Reference: ADR-012 (DI boundaries), ADR-023 (Effect boundaries).

Run: di-effect repo workflow examples --example examples.data_platform.orchestration.factor_scheduler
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

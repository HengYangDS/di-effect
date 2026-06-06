"""Core Result basics example.

Responsibility:
    Demonstrate explicit success and failure channels with ``Result[E, T]``.
Usage:
    Run with ``di-effect repo workflow examples --example examples.core.results.result_basics``.
Boundary:
    Expected business errors use ``Result``; unexpected platform failures stay exceptions.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.core._result_basics.runner import run_result_basics_demo

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the example."""
    return run_result_basics_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

"""Core dependency-injection factory pattern example.

Responsibility:
    Demonstrate factory registration through the core injector.
Usage:
    Run with ``di-effect repo workflow examples --example examples.core.advanced.factory``.
Boundary:
    Core factory composition only; concrete infrastructure stays inside the local example runner.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.core._factory.runner import run_factory_demo

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return run_factory_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

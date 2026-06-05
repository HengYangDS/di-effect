"""Core injector provider-functions example.

Responsibility:
    Demonstrate provider factories, provider dependencies, and lazy object creation.
Usage:
    Run with ``di-effect repo workflow examples --example
    examples.core.dependency_injection.injector_providers``.
Boundary:
    Core provider registration only; database and cache services stay local doubles.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.core._injector_providers.runner import run_injector_providers_demo

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return run_injector_providers_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

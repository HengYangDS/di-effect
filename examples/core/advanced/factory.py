"""Factory pattern example with dependency injection.

Subject: core dependency-injection composition pattern. Reference: ADR-012 (DI boundaries).

Run: di-effect repo workflow examples --example examples.core.advanced.factory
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

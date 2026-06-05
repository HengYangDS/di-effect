"""Tools Layer: Factory Pattern with DI.

Architecture Layer: Tools (Composition Utilities)
Pattern: Factory pattern combined with dependency injection
Reference: ADR-012 (DI boundaries)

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

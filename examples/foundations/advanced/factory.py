"""Tools Layer: Factory Pattern with DI.

Architecture Layer: Tools (Composition Utilities)
Pattern: Factory pattern combined with dependency injection
Reference: ADR-012 (DI boundaries)

Run: di-effect repo workflow examples --example examples.foundations.advanced.factory
"""

# ============================================================================
# Imports
# ============================================================================

from examples.foundations._factory.runner import run_factory_demo

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate factory pattern with DI."""
    return run_factory_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

"""Injector Providers - Factory Functions as Providers.

This example demonstrates the Provider pattern in dependency injection:
- Using factory functions to create instances
- Lazy initialization with providers
- Provider dependencies
- Configuration-based object creation

Run: di-effect repo workflow examples --example examples.foundations.dependency_injection.injector_providers
"""

# ============================================================================
# Imports
# ============================================================================

from examples.foundations._injector_providers.runner import run_injector_providers_demo

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate provider pattern."""
    return run_injector_providers_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

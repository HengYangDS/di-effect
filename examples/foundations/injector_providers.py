"""
Injector Providers - Factory Functions as Providers

This example demonstrates the Provider pattern in dependency injection:
- Using factory functions to create instances
- Lazy initialization with providers
- Provider dependencies
- Configuration-based object creation

Run: python -m examples.foundations.injector_providers
"""

# ============================================================================
# Imports
# ============================================================================

from examples.foundations._injector_providers.providers import provide_cache
from examples.foundations._injector_providers.providers import provide_connection_pool
from examples.foundations._injector_providers.providers import provide_database_config
from examples.foundations._injector_providers.providers import provide_database_connection
from examples.foundations._injector_providers.runner import run_injector_providers_demo
from examples.foundations._injector_providers.services import Cache
from examples.foundations._injector_providers.services import ConnectionPool
from examples.foundations._injector_providers.services import DataService
from examples.foundations._injector_providers.services import DatabaseConfig
from examples.foundations._injector_providers.services import DatabaseConnection

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Cache',
    'ConnectionPool',
    'DataService',
    'DatabaseConfig',
    'DatabaseConnection',
    'provide_cache',
    'provide_connection_pool',
    'provide_database_config',
    'provide_database_connection',
    'run_injector_providers_demo',
]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate provider pattern."""
    return run_injector_providers_demo()


if __name__ == '__main__':
    raise SystemExit(main())

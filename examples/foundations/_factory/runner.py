"""Runner for the factory pattern example."""

# ============================================================================
# Imports
# ============================================================================

from examples.foundations._factory.factories import _create_database_injector
from examples.foundations._factory.implementations import MySQLConfig
from examples.foundations._factory.implementations import MySQLDatabase
from examples.foundations._factory.implementations import PostgresConfig
from examples.foundations._factory.implementations import PostgresDatabase
from examples.foundations._factory.services import DataService

# ============================================================================
# Public API
# ============================================================================


def run_factory_demo() -> int:
    """Demonstrate factory pattern with DI."""
    print('=' * 70)
    print('Tools Layer: Factory Pattern with DI')
    print('=' * 70)
    print()

    print('Example 1: Using PostgreSQL via Factory Lambda')
    print('-' * 70)
    injector_pg = _create_database_injector(PostgresConfig, PostgresDatabase)
    service_pg = injector_pg.resolve(DataService)
    print(f'Result:\n  {service_pg.process()}')
    print()

    print('Example 2: Using MySQL via Factory Lambda')
    print('-' * 70)
    injector_my = _create_database_injector(MySQLConfig, MySQLDatabase)
    service_my = injector_my.resolve(DataService)
    print(f'Result:\n  {service_my.process()}')
    print()

    print('Example 3: Runtime Configuration')
    print('-' * 70)
    print('  ✓ Same DataService code (depends on Database protocol)')
    print('  ✓ Different database implementations (PostgreSQL vs MySQL)')
    print('  ✓ Configured via register(Protocol, factory=lambda: ...)')
    print('  ✓ Factory lambda resolves concrete implementation')
    print()

    print('=' * 70)
    print('[OK] Factory Pattern with DI Demonstrated')
    print('=' * 70)
    print()
    print('Key Takeaways:')
    print('  1. Use Protocols to define interfaces')
    print('  2. Use factories to create concrete implementations')
    print('  3. DI container resolves Protocol to implementation')
    print('  4. Factory pattern allows switching implementations')
    print('  5. Keeps DataService decoupled from concrete DB')
    print('=' * 70)
    return 0

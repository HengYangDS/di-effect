"""Runner for the factory pattern example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import ConsoleOutput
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
    output = ConsoleOutput('di-effect.examples.factory')
    output.section('Tools Layer: Factory Pattern with DI')
    output.blank()

    output.section('Example 1: Using PostgreSQL via Factory Lambda', char='-')
    injector_pg = _create_database_injector(PostgresConfig, PostgresDatabase)
    service_pg = injector_pg.resolve(DataService)
    output.block('Result:\n  {0}'.format(service_pg.process()))
    output.blank()

    output.section('Example 2: Using MySQL via Factory Lambda', char='-')
    injector_my = _create_database_injector(MySQLConfig, MySQLDatabase)
    service_my = injector_my.resolve(DataService)
    output.block('Result:\n  {0}'.format(service_my.process()))
    output.blank()

    output.section('Example 3: Runtime Configuration', char='-')
    output.info('Same DataService code (depends on Database protocol)')
    output.info('Different database implementations (PostgreSQL vs MySQL)')
    output.info('Configured via register(Protocol, factory=lambda: ...)')
    output.info('Factory lambda resolves concrete implementation')
    output.blank()

    output.section('Factory Pattern with DI Demonstrated')
    output.blank()
    output.section('Key Takeaways')
    output.info('1. Use Protocols to define interfaces')
    output.info('2. Use factories to create concrete implementations')
    output.info('3. DI container resolves Protocol to implementation')
    output.info('4. Factory pattern allows switching implementations')
    output.info('5. Keeps DataService decoupled from concrete DB')
    return 0
